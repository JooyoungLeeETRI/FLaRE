"""Generate the eta-sweep sample reconstructions shown on the project page.

    CUDA_VISIBLE_DEVICES=0 python tools/gen_eta_samples.py --pkg <FLaRE code> --ckpt flare_lam8.pkl \
        --sd <sd-turbo> --vae <halfDecoder.ckpt> --out <dir>  mit=<image>  kodim14=<image>

One lam8 checkpoint, eta in {0, 0.2, ..., 1}. The field is eta^3 * completed and the gate threshold
is tau = S * eta^3, so the activation test (completed >= S) does not depend on eta: the active
region is the same at every step and only the amount of message rate inside it changes. Every
reconstruction is a real rANS round trip; rows.json records payload bpp per step.
"""
import json, os, sys
os.environ.setdefault("TORCHDYNAMO_DISABLE", "1"); os.environ.setdefault("XFORMERS_DISABLED", "1")
import argparse
ap = argparse.ArgumentParser(); ap.add_argument("--pkg", required=True); ap.add_argument("--ckpt", required=True)
ap.add_argument("--sd", required=True); ap.add_argument("--vae", required=True); ap.add_argument("--out", required=True)
ap.add_argument("images", nargs="+", help="name=path"); A = ap.parse_args()
PKG = A.pkg; sys.path.insert(0, os.path.join(PKG, "src"))
import numpy as np
from PIL import Image
from flare_field import DeepGazeDensity, build_field, zero_field, operating_point
from flare_codec import FLaRECodec, psnr_rgb
SD, VAE, OUT = A.sd, A.vae, A.out; os.makedirs(OUT, exist_ok=True); RUNG = "lam8"; ETAS = [0.0, 0.2, 0.4, 0.6, 0.8, 1.0]
IMAGES = dict(a.split("=", 1) for a in A.images)
codec = FLaRECodec(A.ckpt, SD, VAE, rung=RUNG, mode="uniform")
eta_q, S, tau_q = operating_point(RUNG, "uniform"); dg = DeepGazeDensity(device="cuda"); res = {}
for name, path in IMAGES.items():
    img = Image.open(path).convert("RGB"); hw = (img.height, img.width); dens, disp = dg(img); res[name] = []
    img.save(os.path.join(OUT, f"{name}_gt.png"))
    for eta in ETAS:
        if eta == 0: f, act, tau = zero_field(hw), np.zeros(hw, bool), tau_q
        else:
            f, act = build_field(dens, disp, hw, eta=eta, selection_level=S); tau = S * eta ** 3
        codec.tau = tau; codec.gate["ns_gate_tau"] = tau
        rec, info = codec.roundtrip(img, f.astype(np.float32), os.path.join(OUT, "t.bin"))
        rec.convert("RGB").save(os.path.join(OUT, f"{name}_eta{int(round(eta*10)):02d}.png"))
        row = dict(eta=eta, bpp=info["bpp_total"], psnr=psnr_rgb(img, rec), active=float(act.mean()))
        res[name].append(row); print(name, row, flush=True)
    if act.any(): Image.fromarray((act * 255).astype(np.uint8)).save(os.path.join(OUT, f"{name}_active.png"))
json.dump(dict(rung=RUNG, eta_q=eta_q, S=S, images=res), open(os.path.join(OUT, "rows.json"), "w"), indent=1)
print("DONE")
