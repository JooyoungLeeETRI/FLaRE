#!/usr/bin/env python3
"""Build samples/ and data/samples.json for the two comparison sliders.

    python3 tools/build_samples.py --teaser <paper>/overleaf/figs/teaser_mit_sources --eta <gen_eta_samples out>

Every image is written as LOSSLESS WebP and read back to confirm it is bit-exact: these are codec
outputs, and their artifacts are the evidence. The one exception to "pixels as decoded" is PerCo,
whose SD-based reimplementation takes a 512x512 input; it is resized to the source size with
Lanczos exactly as in the paper's teaser figure, and labelled as such on the page.
"""
import argparse, json
from pathlib import Path
import numpy as np
from PIL import Image

# label, file, total bpp -- the values printed in the paper's teaser figure
TEASER = [("FLaRE (Ours)", "flare.png", 0.038, ""), ("AEIC-ME", "aeic_me.png", 0.036, ""),
          ("OneDC", "onedc.png", 0.045, ""), ("DiT-IC", "ditic.png", 0.058, ""),
          ("DiffC", "diffc.png", 0.039, ""), ("VTM", "vtm.png", 0.040, ""),
          ("PerCo (SD)", "perco.png", 0.127, "512x512 input, resized for display")]
# The six square text/face crops of the paper's teaser (ROIS in scripts/teaser_mit_v6.py), as
# (x0, y0, x1, y1) in the 1024x768 frame. The page crops them from the full images with CSS.
ROIS = [(505, 368, 610, 473), (466, 130, 526, 190), (518, 63, 580, 125),
        (94, 332, 254, 492), (539, 177, 667, 305), (838, 202, 934, 298)]
SCENES = [("kodim14", "Scene 1"), ("mit", "Scene 2")]


def save(img, dst):
    img = img.convert("RGB"); img.save(dst, format="WEBP", lossless=True, method=6)
    assert np.array_equal(np.asarray(Image.open(dst).convert("RGB")), np.asarray(img)), dst
    return dst.stat().st_size


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--teaser", required=True, type=Path)
    ap.add_argument("--eta", required=True, type=Path); A = ap.parse_args()
    out = Path("samples"); out.mkdir(exist_ok=True); total = 0
    gt = Image.open(A.teaser / "original.png").convert("RGB"); total += save(gt, out / "teaser_gt.webp")
    codecs = []
    for label, f, bpp, note in TEASER:
        im = Image.open(A.teaser / f).convert("RGB")
        if im.size != gt.size:
            assert note, f"{f}: unexpected size {im.size}"; im = im.resize(gt.size, Image.LANCZOS)
        name = f"teaser_{Path(f).stem}.webp"; total += save(im, out / name)
        codecs.append(dict(label=label, src=f"samples/{name}", bpp=bpp, note=note))
    rows = json.loads((A.eta / "rows.json").read_text()); scenes = []
    for key, label in SCENES:
        g = Image.open(A.eta / f"{key}_gt.png"); total += save(g, out / f"eta_{key}_gt.webp"); steps = []
        for r in rows["images"][key]:
            tag = f"eta{int(round(r['eta'] * 10)):02d}"
            total += save(Image.open(A.eta / f"{key}_{tag}.png"), out / f"eta_{key}_{tag}.webp")
            steps.append(dict(eta=r["eta"], src=f"samples/eta_{key}_{tag}.webp", bpp=round(r["bpp"], 4)))
        scenes.append(dict(key=key, label=label, gt=f"samples/eta_{key}_gt.webp", w=g.width, h=g.height, steps=steps))
    data = dict(teaser=dict(gt="samples/teaser_gt.webp", w=gt.width, h=gt.height, rois=ROIS, codecs=codecs),
                eta=dict(rung=rows["rung"], scenes=scenes))
    Path("data").mkdir(exist_ok=True); Path("data/samples.json").write_text(json.dumps(data, indent=1) + "\n")
    print(f"{len(list(out.glob('*.webp')))} images, {total/1e6:.1f} MB, all bit-exact")


if __name__ == "__main__":
    main()
