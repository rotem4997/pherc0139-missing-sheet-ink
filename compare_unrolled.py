#!/usr/bin/env python3
"""Compare this ink map with AndreasHad's unrolling of the whole scroll.

  git clone https://github.com/AndreasHad04/pherc139-unrolled
  python compare_unrolled.py pherc139-unrolled      # we used commit 2ec6b49

For every point of the candidate trace this finds the nearest of his turns, and
looks up his Studio ink map there. His surfaces and his ink model are not ours.
"""
import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFont
from scipy.ndimage import gaussian_filter, map_coordinates
from scipy.spatial import cKDTree

from inkmap import MAP, MESH, ROOT, load

Image.MAX_IMAGE_PIXELS = None
K = 5  # samples per mesh node
NEAR = 8  # voxels
# x0, y0, x1, y1 at 5 samples per node
AREAS = {"mid": (240, 570, 520, 720), "rho": (640, 1090, 920, 1260), "top left": (80, 30, 560, 240)}


def sample(a, m, n):
    """Points on a mesh, n per node side, with their row and column."""
    rows, cols = (np.arange((s - 1) * n) / n for s in m.shape)
    i, j = np.meshgrid(rows, cols, indexing="ij")
    ok = map_coordinates(m.astype(float), [i, j], order=1) > 0.999
    i, j = i[ok], j[ok]
    return np.stack([map_coordinates(np.where(m, a[..., c], 0), [i, j], order=1) for c in range(3)], -1), i, j


def main(folder):
    a, m = load(MESH)
    grid = np.meshgrid(*(np.arange(s * K) / K for s in m.shape), indexing="ij")
    ok = map_coordinates(m.astype(float), grid, order=1) > 0.999
    p = np.stack([map_coordinates(np.where(m, a[..., c], 0), grid, order=1)[ok] for c in range(3)], -1)
    lo, hi = p.min(0) - 60, p.max(0) + 60
    dist, turn, ink = np.full(len(p), np.inf), np.zeros(len(p), "u1"), np.zeros(len(p), "f4")
    for t in range(40, 48):
        q, mq = load(folder / f"turns/PHerc0139_t{t:03d}")
        mq &= ((q > lo) & (q < hi)).all(-1)
        rows = np.flatnonzero(mq.any(1))
        if not len(rows):
            continue
        r0, r1 = rows[0], rows[-1] + 1
        x, i, j = sample(q[r0:r1], mq[r0:r1], 4)
        d, n = cKDTree(x).query(p, workers=-1)
        b = d < dist
        picture = np.asarray(Image.open(folder / f"ink/PHerc0139_t{t:03d}.jpg").convert("L")).astype("f4")
        dist[b], turn[b] = d[b], t
        ink[b] = 255 - map_coordinates(picture, [(i[n[b]] + r0) * 4, j[n[b]] * 4], order=1)  # ink is dark in his maps

    def full(v, fill):
        out = np.full(ok.shape, fill, v.dtype)
        out[ok] = v
        return out

    near = full(dist, np.inf) < NEAR
    turn, theirs = full(turn, 0), np.where(near, full(ink, 0), 0)
    print("distance to the nearest turn, median: %.1f voxels" % np.median(dist))
    ours = np.asarray(Image.open(MAP)).astype("f4")
    h, w = ok.shape
    ours = ours[: h * 4, : w * 4].reshape(h, 4, w, 4).mean((1, 3))
    u, v = gaussian_filter(ours, 1.5), gaussian_filter(theirs, 1.5)
    rng = np.random.default_rng(0)
    for name, (x0, y0, x1, y1) in AREAS.items():
        s = np.s_[y0:y1, x0:x1]
        k = near[s]
        chance = []
        while len(chance) < 1000:  # our area against his map at other places
            y, x = rng.integers(0, h - (y1 - y0)), rng.integers(0, w - (x1 - x0))
            o = np.s_[y : y + y1 - y0, x : x + x1 - x0]
            kk = k & near[o]
            if kk.sum() > 0.8 * k.sum() and max(abs(y - y0), abs(x - x0)) > 40:
                chance.append(np.corrcoef(u[s][kk], v[o][kk])[0, 1])
        t, c = np.unique(turn[s][ok[s]], return_counts=True)
        share = {int(i): f"{n / c.sum():.0%}" for i, n in zip(t, c) if n > 0.005 * c.sum()}
        print(f"{name}: correlation {np.corrcoef(u[s][k], v[s][k])[0, 1]:.2f}; elsewhere 99% below {np.percentile(chance, 99):.2f}, highest {max(chance):.2f}; turns {share}")
    Image.fromarray(theirs.astype("u1")).save(ROOT / "results/andreashad-studio-on-trace.png")
    Image.fromarray(turn).save(ROOT / "results/andreashad-turns-on-trace.png")

    def grey(x):
        a, b = np.percentile(x, 45), np.percentile(x, 99)
        return Image.fromarray((np.clip((x - a) / (b - a), 0, 1) * 255).astype("u1"))

    font, width, y = ImageFont.load_default(size=26), 900, 0
    sheet = Image.new("L", (2 * width + 12, 2000), 20)
    d = ImageDraw.Draw(sheet)
    for name, (x0, y0, x1, y1) in AREAS.items():
        size = (width, width * (y1 - y0) // (x1 - x0))
        for c, (label, v) in enumerate((("this map, Reader V3", ours), ("AndreasHad's map, Studio", theirs))):
            d.text((c * (width + 12) + 8, y + 6), f"{name}: {label}", fill=255, font=font)
            sheet.paste(grey(v[y0:y1, x0:x1]).resize(size), (c * (width + 12), y + 42))
        y += size[1] + 48
    sheet.crop((0, 0, sheet.width, y)).save(ROOT / "figures/andreashad-letters.png")


if __name__ == "__main__":
    if len(sys.argv) != 2:
        raise SystemExit(__doc__)
    main(Path(sys.argv[1]))
