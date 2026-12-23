#!/usr/bin/env python3
"""Check the candidate trace for sheet jumps with OneSheet, and draw the result.

  python onesheet_check.py export          write output/for-onesheet, the trace in 2.4 um voxels
  # in the OneSheet v0.17.0 kit (onesheet-clean.zip from its releases page):
  uv run --frozen clean_mesh.py .../output/for-onesheet pieces --scroll PHerc0139
  python onesheet_check.py draw pieces/for-onesheet
"""
import json
import sys
from pathlib import Path

import numpy as np
import requests
import tifffile
from PIL import Image, ImageDraw, ImageFont

from inkmap import BUCKET, MAP, MESH, ROOT, WINDOWS, load

TRANSFORM = BUCKET + "transforms/20260102150214-to-20250728140407-r2/fit/transform.json"
COLOURS = [(51, 140, 255), (51, 204, 115), (255, 191, 26), (191, 115, 255), (26, 204, 204), (255, 128, 191)]


def export():
    r = requests.get(TRANSFORM, timeout=60)
    r.raise_for_status()
    t = np.array(r.json()["transformation_matrix"])
    a, m = load(MESH)
    fine = np.where(m[..., None], (a - t[:, 3]) @ np.linalg.inv(t[:, :3]).T, -1).astype("f4")
    # The kit reads every fourth vertex of a PHerc0139 mesh, so repeat ours four times.
    fine = fine.repeat(4, 0).repeat(4, 1)
    d = ROOT / "output" / "for-onesheet"
    d.mkdir(parents=True, exist_ok=True)
    for c, plane in zip("xyz", np.moveaxis(fine, -1, 0)):
        tifffile.imwrite(d / f"{c}.tif", plane)
    (d / "meta.json").write_text(json.dumps({"type": "seg", "format": "tifxyz", "uuid": d.name, "scale": [0.05, 0.05]}))
    print("saved", d)


def draw(folder):
    a, m = load(MESH)
    pieces = np.zeros(m.shape, "u1")
    size = {}
    for f in Path(folder).glob("*.tifxyz"):
        meta = json.loads((f / "meta.json").read_text())
        r, c = meta["onesheet_origin_rc"]
        g = tifffile.imread(f / "x.tif") > 0
        pieces[r : r + g.shape[0], c : c + g.shape[1]][g] = meta["onesheet_id"]
        size[meta["onesheet_id"]] = meta["area_cm2"]
    np.save(ROOT / "results/onesheet-pieces.npy", pieces)
    order = sorted(size, key=size.get, reverse=True)
    print(len(order), "pieces; largest (cm2):", [round(size[i], 1) for i in order[:3]])
    ink = np.asarray(Image.open(MAP))[::4, ::4].astype(float)
    big = lambda x: x.repeat(5, 0).repeat(5, 1)[: ink.shape[0], : ink.shape[1]]
    colour = np.full((256, 3), 72.0)
    colour[0] = (56, 10, 10)
    for i, c in zip(order, COLOURS):
        colour[i] = np.array(c) * 0.38
    w = np.clip((ink - 50) / 160, 0, 1)[..., None]
    rgb = (colour[big(pieces)] * (1 - w) + 255 * w) * big(m)[..., None]
    im = Image.fromarray(rgb.astype("u1"))
    d = ImageDraw.Draw(im)
    for n, (i, j, h, k) in WINDOWS.items():
        d.rectangle([j * 5, i * 5, (j + k) * 5, (i + h) * 5], outline=(255, 170, 0), width=4)
        d.text((j * 5, i * 5 - 34), n, fill=(255, 170, 0), font=ImageFont.load_default(size=28))
    im.save(ROOT / "figures/onesheet-pieces.png")


if __name__ == "__main__":
    if sys.argv[1:] == ["export"]:
        export()
    elif len(sys.argv) == 3 and sys.argv[1] == "draw":
        draw(sys.argv[2])
    else:
        raise SystemExit(__doc__)
