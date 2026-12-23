"""Rebuild the figures from the files in results/."""
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFont

R = Path(__file__).resolve().parent.parent
Image.MAX_IMAGE_PIXELS = None
FULL = np.asarray(Image.open(R / "results/ink-map-v3-scan1.png")).astype(float)
WINDOWS = {"mid": (114, 48, 30, 56), "rho": (218, 128, 34, 56)}
PUBLISHED = (186, 99, 566, 219)  # approximate Interleaf strip, x0 y0 x1 y1, in quarter-size pixels
font = lambda n: ImageFont.load_default(size=n)


def grey(v):  # stretched per panel, so brightness is not comparable between panels
    lo, hi = np.percentile(v, 40), np.percentile(v, 99.3)
    return Image.fromarray((np.clip((v - lo) / (hi - lo), 0, 1) * 255).astype("u1")).convert("RGB")


m = grey(FULL[::4, ::4])
d = ImageDraw.Draw(m)
for n, (i, j, a, b) in WINDOWS.items():
    d.rectangle([j * 5, i * 5, (j + b) * 5, (i + a) * 5], outline=(255, 170, 0), width=5)
    d.text((j * 5, i * 5 - 34), n, fill=(255, 170, 0), font=font(28))
d.rectangle([v * 1.0 for v in PUBLISHED], outline=(80, 190, 255), width=5)
m.save(R / "figures/full-map.png")

W, G = 640, 12
rows = []
for n, (i, j, a, b) in WINDOWS.items():
    crop = FULL[i * 20 : (i + a) * 20, j * 20 : (j + b) * 20]
    v = [crop] + [np.asarray(Image.open(R / f"results/{n}-{k}.png")).astype(float) for k in ("v3-scan2", "v5-scan1")]
    rows.append((n, [grey(x).resize((W, W * a // b)) for x in v]))
H = sum(r[1][0].height + 50 for r in rows)
c = Image.new("RGB", (3 * W + 2 * G, H), (20, 20, 20))
d, y = ImageDraw.Draw(c), 0
for n, ims in rows:
    for k, (im, t) in enumerate(zip(ims, ("Reader V3, scan 1", "Reader V3, scan 2", "Reader V5, scan 1"))):
        d.text((k * (W + G) + 6, y + 10), f"{n}: {t}", fill="white", font=font(24))
        c.paste(im, (k * (W + G), y + 45))
    y += ims[0].height + 50
c.save(R / "figures/letters.png")
