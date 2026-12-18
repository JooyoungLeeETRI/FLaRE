#!/usr/bin/env python3
"""Build the project page's image assets from the paper's figure sources.

The paper tree is not part of this repository, so point the script at it:

    python3 tools/build_assets.py --figs /path/to/paper/overleaf/figs

Outputs land in assets/ and are recorded in assets/MANIFEST.json together with
the SHA256 of the source each one came from, so a re-run rebuilds only what
changed and a reviewer can tell which revision of a figure is on the page.

THE RULE THIS SCRIPT ENFORCES
-----------------------------
A reconstruction's visible compression artifacts are the evidence the paper is
arguing about. Re-encoding one with a lossy web codec silently replaces those
artifacts with WebP's or JPEG's own. So every figure that carries codec output
is written as lossless PNG, and `webp` is permitted only for entries explicitly
marked as non-measurement imagery. Anything with text in it (a UI screenshot,
say) is written as lossless WebP instead, which is smaller than PNG anyway.

Vector figures go to SVG via pdftocairo. The script refuses to make an SVG of a
PDF that has embedded raster images: cairo would base64 them into the SVG,
producing a file both enormous and lossy-resampled. If pdfimages reports images
in a source listed as `svg`, that is a manifest error and the build stops.

Requires: poppler-utils (pdftocairo, pdfimages, pdfinfo) and Pillow.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import re
import shutil
import subprocess
import sys
from dataclasses import dataclass, field
from pathlib import Path

try:
    from PIL import Image
except ImportError:
    sys.exit("Pillow is required: pip install Pillow")


@dataclass
class Asset:
    """One figure. `src` is a filename inside --figs; `out` is under assets/."""

    src: str
    kind: str          # "svg" | "png" | "webp"
    width: int | None = None   # target pixel width; None keeps the source size
    note: str = ""
    # Only meaningful for a LOSSY "webp": a positive assertion that nothing in
    # this image is being measured, so lossy encoding cannot destroy evidence.
    not_measurement: bool = False
    # "webp" written losslessly. Smaller than PNG and artifact-free, so it needs
    # no such assertion. This is the right choice for anything with text in it.
    lossless: bool = False

    @property
    def stem(self) -> str:
        return Path(self.src).stem

    @property
    def out(self) -> str:
        return f"{self.stem}.{self.kind}"


# --------------------------------------------------------------------------
# The manifest. Vector/raster was determined with `pdfimages -list`; see the
# `imgs=` column printed by --audit.
# --------------------------------------------------------------------------

MANIFEST: list[Asset] = [
    # --- pure vector: plots and curves -------------------------------------
    Asset("rd_lpips.pdf", "svg", note="RD, LPIPS"),
    Asset("rd_fid.pdf", "svg", note="RD, FID"),
    Asset("rd_psnr.pdf", "svg", note="RD, PSNR"),
    Asset("rd_dists.pdf", "svg", note="RD, DISTS"),
    Asset("roi_rd_inregion.pdf", "svg", note="in-region RD"),
    Asset("roi_rd_total.pdf", "svg", note="whole-image RD"),
    Asset("bdrate_radar.pdf", "svg", note="BD-rate radar"),
    Asset("subjective_mos_small.pdf", "svg", note="subjective MOS"),
    Asset("excess_terciles_main.pdf", "svg", note="MOS gain by excess tercile"),
    Asset("task_face.pdf", "svg", note="task metric, faces"),
    Asset("task_plate_small.pdf", "svg", note="task metric, plates"),
    Asset("task_logo_small.pdf", "svg", note="task metric, logos"),

    # --- raster-bearing: lossless PNG only ---------------------------------
    # Widths are chosen so the fine crops stay legible at 2x on an 800-1100 px
    # column. Anything carrying codec output stays here, never in webp.
    Asset("teaser_mit.pdf", "png", 2000, "teaser; codec output"),
    Asset("qualitative_best.pdf", "png", 2400, "qualitative comparison; codec output"),
    Asset("architecture.pdf", "png", 2000, "architecture diagram"),
    Asset("attention_preprocessing.pdf", "png", 1600, "field preprocessing"),
    Asset("field_gallery.pdf", "png", 1400, "task-driven field gallery"),
    Asset("scale_maps.pdf", "png", 1600, "scale maps"),

    # --- a screenshot: lossless webp --------------------------------------
    # Measured at q=90 this lands at 42.6 dB with a max absolute error of 55,
    # i.e. visible ringing on the UI text, to save 262 kB out of a ~7 MB page.
    # Not a trade worth making; lossless webp still beats PNG (335 vs 474 kB).
    Asset("dsis_screenshot.png", "webp", 1400, "DSIS study UI", lossless=True),
]

WEBP_QUALITY = 90

# The social-card image, composed from the teaser after it is built. Link
# previews are cropped to roughly 1.91:1; the teaser is wider than that, so it
# is letterboxed rather than cropped -- cutting it would drop the very crops
# the figure exists to show.
SOCIAL = {"from": "teaser_mit.png", "out": "social.png", "size": (1200, 630),
          "bg": (255, 255, 255)}


# --------------------------------------------------------------------------


def run(cmd: list[str]) -> str:
    p = subprocess.run(cmd, capture_output=True, text=True)
    if p.returncode != 0:
        raise RuntimeError(f"{cmd[0]} failed: {' '.join(cmd)}\n{p.stderr.strip()}")
    return p.stdout


def sha256(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def pdf_width_pt(pdf: Path) -> float:
    out = run(["pdfinfo", str(pdf)])
    m = re.search(r"^Page size:\s+([\d.]+) x ([\d.]+)", out, re.M)
    if not m:
        raise RuntimeError(f"could not read the page size of {pdf.name}")
    return float(m.group(1))


def pdf_image_count(pdf: Path) -> int:
    out = run(["pdfimages", "-list", str(pdf)])
    rows = [l for l in out.splitlines()[2:] if l.strip()]
    return len(rows)


def need_rebuild(src: Path, dst: Path, recorded: dict | None, force: bool) -> bool:
    if force or not dst.exists() or recorded is None:
        return True
    return recorded.get("src_sha256") != sha256(src)


def build_svg(src: Path, dst: Path) -> None:
    n = pdf_image_count(src)
    if n:
        raise RuntimeError(
            f"{src.name} is listed as 'svg' but carries {n} embedded raster image(s). "
            f"cairo would base64 them into the SVG. Move it to kind='png'."
        )
    run(["pdftocairo", "-svg", str(src), str(dst)])


def build_raster(asset: Asset, src: Path, dst: Path, tmp: Path) -> None:
    if src.suffix.lower() == ".pdf":
        width_pt = pdf_width_pt(src)
        target = asset.width or round(width_pt * 150 / 72)
        dpi = target * 72.0 / width_pt
        stem = tmp / asset.stem
        run(["pdftocairo", "-png", "-r", f"{dpi:.4f}", "-singlefile", str(src), str(stem)])
        img = Image.open(stem.with_suffix(".png"))
    else:
        img = Image.open(src)
        if asset.width and img.width != asset.width:
            h = round(img.height * asset.width / img.width)
            img = img.resize((asset.width, h), Image.LANCZOS)

    img = img.convert("RGB")

    if asset.kind == "png":
        img.save(dst, format="PNG", optimize=True)
    elif asset.kind == "webp":
        if asset.lossless:
            img.save(dst, format="WEBP", lossless=True, method=6)
            return
        if not asset.not_measurement:
            raise RuntimeError(
                f"{asset.src} is set to webp without not_measurement=True. "
                f"Lossy encoding is only allowed for imagery nothing is measured in."
            )
        img.save(dst, format="WEBP", quality=WEBP_QUALITY, method=6)
    else:
        raise RuntimeError(f"unknown kind {asset.kind!r}")


def build_social(out: Path) -> dict | None:
    src = out / SOCIAL["from"]
    if not src.exists():
        return None
    w, h = SOCIAL["size"]
    card = Image.new("RGB", (w, h), SOCIAL["bg"])
    with Image.open(src) as im:
        im = im.convert("RGB")
        scale = min(w / im.width, h / im.height)
        im = im.resize((round(im.width * scale), round(im.height * scale)), Image.LANCZOS)
        card.paste(im, ((w - im.width) // 2, (h - im.height) // 2))
    dst = out / SOCIAL["out"]
    card.save(dst, format="PNG", optimize=True)
    return {"out": SOCIAL["out"], "src": SOCIAL["from"], "kind": "png",
            "src_sha256": sha256(src), "bytes": dst.stat().st_size,
            "size": [w, h], "note": "social card, letterboxed from the teaser"}


def audit(figs: Path) -> int:
    print(f"{'source':<30} {'kind':<5} {'page pt':>12} {'imgs':>5}  {'MB':>6}  note")
    bad = 0
    for a in MANIFEST:
        src = figs / a.src
        if not src.exists():
            print(f"{a.src:<30} {'-':<5} {'MISSING':>12}")
            bad += 1
            continue
        mb = src.stat().st_size / 1e6
        if src.suffix.lower() == ".pdf":
            n = pdf_image_count(src)
            size = f"{pdf_width_pt(src):.0f}"
        else:
            n, size = 0, str(Image.open(src).width)
        flag = ""
        if a.kind == "svg" and n:
            flag = "  <-- RASTER IN AN SVG ENTRY"
            bad += 1
        print(f"{a.src:<30} {a.kind:<5} {size:>12} {n:>5}  {mb:6.2f}  {a.note}{flag}")
    return bad


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--figs", required=True, type=Path,
                    help="the paper's figs/ directory")
    ap.add_argument("--out", type=Path, default=Path("assets"))
    ap.add_argument("--force", action="store_true", help="rebuild even if unchanged")
    ap.add_argument("--audit", action="store_true",
                    help="classify the sources and exit without building")
    args = ap.parse_args()

    figs: Path = args.figs.expanduser().resolve()
    if not figs.is_dir():
        return print(f"no such directory: {figs}") or 2

    for tool in ("pdftocairo", "pdfimages", "pdfinfo"):
        if shutil.which(tool) is None:
            return print(f"{tool} not found (install poppler-utils)") or 2

    if args.audit:
        return 1 if audit(figs) else 0

    out: Path = args.out
    out.mkdir(parents=True, exist_ok=True)
    mpath = out / "MANIFEST.json"
    old = {}
    if mpath.exists():
        old = {e["out"]: e for e in json.loads(mpath.read_text())["assets"]}

    tmp = out / ".tmp"
    tmp.mkdir(exist_ok=True)

    records, built, skipped, failed = [], 0, 0, 0
    for a in MANIFEST:
        src, dst = figs / a.src, out / a.out
        if not src.exists():
            print(f"  MISSING  {a.src}")
            failed += 1
            continue
        if not need_rebuild(src, dst, old.get(a.out), args.force):
            records.append(old[a.out])
            skipped += 1
            continue
        try:
            if a.kind == "svg":
                build_svg(src, dst)
            else:
                build_raster(a, src, dst, tmp)
        except RuntimeError as e:
            print(f"  FAILED   {a.src}: {e}")
            failed += 1
            continue

        rec = {"out": a.out, "src": a.src, "kind": a.kind,
               "src_sha256": sha256(src), "bytes": dst.stat().st_size,
               "note": a.note}
        if a.kind != "svg":
            with Image.open(dst) as im:
                rec["size"] = list(im.size)
        records.append(rec)
        built += 1
        dims = "x".join(map(str, rec.get("size", []))) or "vector"
        print(f"  built    {a.out:<34} {dims:>12}  {rec['bytes']/1e6:6.2f} MB")

    card = build_social(out)
    if card:
        records = [r for r in records if r["out"] != card["out"]] + [card]
        print(f"  built    {card['out']:<34} "
              f"{'x'.join(map(str, card['size'])):>12}  {card['bytes']/1e6:6.2f} MB")

    shutil.rmtree(tmp, ignore_errors=True)
    records.sort(key=lambda r: r["out"])
    mpath.write_text(json.dumps(
        {"generated_from": str(figs), "assets": records}, indent=2) + "\n")

    total = sum(r["bytes"] for r in records)
    print(f"\n{built} built, {skipped} unchanged, {failed} failed"
          f"  |  {len(records)} assets, {total/1e6:.1f} MB total")
    return 1 if failed else 0


if __name__ == "__main__":
    raise SystemExit(main())
