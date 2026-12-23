#!/usr/bin/env python3
"""Ink map of the untraced PHerc. 139 sheet between w045/w046 and w047.

  python inkmap.py setup                       download pinned code, weights and meshes
  python inkmap.py window mid                  re-run one area and compare it with results/
  python inkmap.py window rho --scan 2         same area on the second scan
  python inkmap.py window mid --reader v5      same area with Reader V5
  python inkmap.py map --workers 4             re-run the whole map (resumable)
"""
import argparse
import hashlib
import importlib
import multiprocessing as mp
import os
import re
import subprocess
import sys
import threading
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import numpy as np
import requests
import tifffile
from PIL import Image
from scipy.ndimage import gaussian_filter, map_coordinates

ROOT = Path(__file__).resolve().parent
CACHE = ROOT / "cache"
MESH = ROOT / "mesh" / "PHerc0139-45-47-review.tifxyz"
MAP = ROOT / "results" / "ink-map-v3-scan1.png"
BUCKET = "https://vesuvius-challenge-open-data.s3.amazonaws.com/PHerc0139/"
SCANS = {
    1: ("20250728140407-9.362um", "20250728140407-9.362um-1.2m-113keV-masked.zarr"),
    2: ("20251107132835-9.362um", "20251107132835-9.362um-1.2m-113keV-pag0-masked.zarr"),
}
TRACES = {"w045": "20260126000000-w045_2026012619", "w047": "20260206000001-w047_2026020613"}
REPOS = {
    "scroll-layers": ("https://github.com/andreaenea0/scroll-layers", "0e742c25d2cf1f89bb1466184f0eff26fc2e3136"),
    "reader-v5": ("https://github.com/DomRusso2/reader-v5", "6b9b3d21120c688786dc6e27746963b84d508aae"),
}
V5_URL = "https://huggingface.co/domenicor046/reader-v5/resolve/main/reader-v5.pt"
V5_SHA256 = "f0b95b10be83ffdfc92005646b268266768b5b466205a4969b3ea9554d8ef826"
PX = 20  # map pixels per mesh node, about one voxel each
# first row, first column, rows, columns, in mesh nodes
WINDOWS = {"mid": (114, 48, 30, 56), "rho": (218, 128, 34, 56)}


def paths():
    sys.path[:0] = [str(CACHE / "scroll-layers"), str(CACHE / "villa-reader"), str(CACHE / "reader-v5" / "src")]


def setup(_):
    (CACHE / "villa-reader").mkdir(parents=True, exist_ok=True)
    for name, (url, commit) in REPOS.items():
        d = CACHE / name
        if not d.exists():
            subprocess.run(["git", "clone", "-q", "--filter=blob:none", "--no-checkout", url, str(d)], check=True)
        subprocess.run(["git", "-C", str(d), "checkout", "-q", commit], check=True)
    paths()
    from recto.winding import ink_setup

    ink_setup.install(CACHE / "villa-reader")
    importlib.invalidate_caches()
    from recto.winding import ink_reader_v3  # needs the files installed above

    ink_reader_v3.reader(CACHE / "reader-v3.pth", fetch=True)
    v5 = CACHE / "reader-v5.pt"
    if not v5.exists():
        urllib.request.urlretrieve(V5_URL, v5)
    if hashlib.sha256(v5.read_bytes()).hexdigest() != V5_SHA256:
        raise SystemExit("reader-v5.pt does not match the version we used")
    for w, seg in TRACES.items():
        for scan, _vol in SCANS.values():
            d = CACHE / "traces" / w / scan
            d.mkdir(parents=True, exist_ok=True)
            for c in "xyz":
                if not (d / f"{c}.tif").exists():
                    r = requests.get(f"{BUCKET}segments/{seg}/mesh/{seg[:14]}-on-{scan}-t2.tifxyz/{c}.tif", timeout=60)
                    r.raise_for_status()
                    (d / f"{c}.tif").write_bytes(r.content)
    print("ready")


def load(d):
    a = np.stack([tifffile.imread(Path(d) / f"{c}.tif") for c in "xyz"], -1).astype(float)
    return a, (a > 0).all(-1)


def surface(scan):
    """The candidate surface in the coordinates of scan 1 or scan 2."""
    a, m = load(MESH)
    if scan == 1:
        return a, m
    src, dst = [], []
    for w in TRACES:
        p, mp_ = load(CACHE / "traces" / w / SCANS[1][0])
        q, mq = load(CACHE / "traces" / w / SCANS[2][0])
        k = mp_ & mq
        src.append(p[k])
        dst.append(q[k])
    src, dst = np.concatenate(src), np.concatenate(dst)
    c = src.mean(0)
    h = np.c_[src - c, np.ones(len(src))]
    affine = np.linalg.lstsq(h, dst, rcond=None)[0]
    print("affine rms (voxels): %.3f" % np.sqrt(((h @ affine - dst) ** 2).sum(1).mean()))
    moved = np.concatenate([a - c, np.ones((*m.shape, 1))], -1) @ affine
    return np.where(m[..., None], moved, 0), m


class Volume:
    """Level 0 of a public OME-Zarr scan: uint8, 128^3 chunks, z/y/x order."""

    def __init__(self, scan):
        self.url = f"{BUCKET}volumes/{SCANS[scan][1]}/0/"
        self.chunks = {}
        self.local = threading.local()

    def fetch(self, k):
        if not hasattr(self.local, "s"):
            self.local.s = requests.Session()
        for attempt in range(4):
            try:
                r = self.local.s.get(self.url + "/".join(map(str, k)), timeout=40)
                if r.status_code in (403, 404):  # masked chunks are not stored
                    self.chunks[k] = np.zeros((128,) * 3, "u1")
                    return
                r.raise_for_status()
                self.chunks[k] = np.frombuffer(r.content, "u1").reshape(128, 128, 128)
                return
            except (requests.RequestException, ValueError):
                if attempt == 3:
                    raise

    def layers(self, a, m, i0, j0, ni, nj, depth):
        """Sample `depth` layers, one voxel apart, along the surface normal."""
        grid = np.meshgrid(np.arange(ni * PX) / PX + i0, np.arange(nj * PX) / PX + j0, indexing="ij")
        p = np.stack([map_coordinates(np.where(m, a[..., c], 0), grid, order=1) for c in range(3)], -1)
        ok = map_coordinates(m.astype(float), grid, order=1) > 0.999
        out = np.zeros((*ok.shape, depth), "u1")
        if not ok.any():
            return out, ok
        s = np.stack([gaussian_filter(p[..., c], 8) for c in range(3)], -1)
        n = np.cross(np.gradient(s, axis=0), np.gradient(s, axis=1))
        n /= np.linalg.norm(n, axis=-1)[..., None] + 1e-9
        planes = [(p + n * ((depth - 1) / 2 - d))[..., ::-1][ok] for d in range(depth)]
        need = set()
        for q in (planes[0], planes[depth // 2], planes[-1]):
            for o in (-1, 1):
                need |= set(map(tuple, np.unique(((q + o) // 128).astype(int), axis=0).tolist()))
        with ThreadPoolExecutor(24) as ex:
            list(ex.map(self.fetch, [k for k in need if k not in self.chunks]))
        lo = np.min([q.min(0) for q in planes], 0).astype(int) // 128
        hi = np.max([q.max(0) for q in planes], 0).astype(int) // 128
        block = np.zeros((hi - lo + 1) * 128, "u1")
        for k in np.ndindex(*(hi - lo + 1)):
            key = tuple(int(x) for x in np.array(k) + lo)
            if key in self.chunks:
                block[tuple(slice(x * 128, x * 128 + 128) for x in k)] = self.chunks[key]
        for d, q in enumerate(planes):
            out[..., d][ok] = map_coordinates(block, (q - lo * 128).T, order=1)
        return out, ok


def reader_v3(threads):
    from recto.winding import ink_reader_v3

    f = ink_reader_v3.reader(CACHE / "reader-v3.pth", threads=threads, fp32=True)
    return lambda x, _valid: f(x)


def published():
    Image.MAX_IMAGE_PIXELS = None
    return np.asarray(Image.open(MAP)).astype("f4") / 255


def window(o):
    paths()
    i, j, ni, nj = WINDOWS[o.name]
    a, m = surface(o.scan)
    vol = Volume(o.scan)
    if o.reader == "v3":
        model = reader_v3(o.threads)
        near = [t for t in tiles(m) if i - TILE < t[0] < i + ni and j - TILE < t[1] < j + nj]
        done = []
        for n, t in enumerate(near, 1):
            done.append((t, read_tile(model, vol, a, m, *t)))
            print(f"tile {n}/{len(near)}", end="\r", flush=True)
        p = blend(done, m.shape)[i * PX : (i + ni) * PX, j * PX : (j + nj) * PX]
        ok = p > 0
    else:
        import torch
        from reader_v5.infer import read_slab
        from reader_v5.network import load_reader

        torch.set_num_threads(o.threads)
        b, ok = vol.layers(a, m, i, j, ni, nj, 21)
        net = load_reader(str(CACHE / "reader-v5.pt"), "cpu")
        # reverse=True is the layer order that shows strokes on this sheet
        p = read_slab(net, np.moveaxis(b, -1, 0), reverse=True, overlap=0.25, batch_size=1, device="cpu")[0]
    ref = published()[i * PX : (i + ni) * PX, j * PX : (j + nj) * PX]
    p = np.nan_to_num(np.asarray(p, "f4"))
    r = np.corrcoef(gaussian_filter(p, 4)[ok], gaussian_filter(ref, 4)[ok])[0, 1]
    dest = ROOT / "output" / f"{o.name}-{o.reader}-scan{o.scan}.png"
    dest.parent.mkdir(exist_ok=True)
    Image.fromarray((np.clip(p, 0, 1) * 255).astype("u1")).save(dest)
    print(f"{o.name}, reader {o.reader}, scan {o.scan}: correlation with the published map {r:.2f}; saved {dest}")


TILE, STEP = 20, 13  # nodes
SIDE = 384  # pixels read per tile


def tiles(m):
    h, w = m.shape
    return [
        (i, j)
        for i in range(0, h - TILE, STEP)
        for j in range(0, w - TILE, STEP)
        if m[i : i + TILE + 1, j : j + TILE + 1].mean() > 0.25
    ]


def read_tile(model, vol, a, m, i, j):
    from recto.winding.read_one import direction

    b, ok = vol.layers(a, m, i, j, TILE, TILE, 18)
    b, ok = b[:SIDE, :SIDE], ok[:SIDE, :SIDE]
    p = direction(model, b, ok) if ok.any() else np.zeros(ok.shape, "f4")
    return np.where(ok, p, np.nan).astype("f2")


def blend(done, shape):
    """Join overlapping tiles, fading each one out towards its edges."""
    h, w = (x * PX for x in shape)
    num = np.zeros((h + TILE * PX, w + TILE * PX), "f4")
    den = num.copy()
    ramp = np.minimum(np.arange(SIDE) + 1, SIDE - np.arange(SIDE)).clip(0, 96) / 96
    weight = np.outer(ramp, ramp)
    for (i, j), p in done:
        k = np.isfinite(p)
        s = np.s_[i * PX : i * PX + SIDE, j * PX : j * PX + SIDE]
        num[s] += np.where(k, p, 0) * weight
        den[s] += k * weight
    return np.where(den > 0, num / np.maximum(den, 1e-6), 0)[:h, :w]


def work(rank, count, scan, folder):
    paths()
    model = reader_v3(1)
    a, m = surface(scan)
    vol = Volume(scan)
    jobs = tiles(m)
    for i, j in [t for q, t in enumerate(jobs) if q * count // len(jobs) == rank]:
        f = folder / f"{i}_{j}.npy"
        if f.exists():
            continue
        if len(vol.chunks) > 500:
            vol.chunks.clear()
        part = folder / f"{i}_{j}.part.npy"
        np.save(part, read_tile(model, vol, a, m, i, j))
        os.replace(part, f)


def full(o):
    folder = ROOT / "output" / f"tiles-scan{o.scan}"
    folder.mkdir(parents=True, exist_ok=True)
    ctx = mp.get_context("spawn")
    ps = [ctx.Process(target=work, args=(r, o.workers, o.scan, folder)) for r in range(o.workers)]
    for p in ps:
        p.start()
    for p in ps:
        p.join()
    if any(p.exitcode for p in ps):
        raise SystemExit("a worker failed; run the command again to resume")
    _, m = load(MESH)
    names = {f: re.fullmatch(r"(\d+)_(\d+)", f.stem) for f in folder.glob("*.npy")}
    q = blend((((int(t[1]), int(t[2])), np.load(f)) for f, t in names.items() if t), m.shape)
    dest = ROOT / "output" / f"ink-map-v3-scan{o.scan}.png"
    Image.fromarray((np.clip(q, 0, 1) * 255).round().astype("u1")).save(dest)
    print("saved", dest)


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    s = p.add_subparsers(required=True)
    s.add_parser("setup").set_defaults(f=setup)
    q = s.add_parser("window")
    q.add_argument("name", choices=WINDOWS)
    q.add_argument("--scan", type=int, choices=SCANS, default=1)
    q.add_argument("--reader", choices=("v3", "v5"), default="v3")
    q.add_argument("--threads", type=int, default=4)
    q.set_defaults(f=window)
    q = s.add_parser("map")
    q.add_argument("--scan", type=int, choices=SCANS, default=1)
    q.add_argument("--workers", type=int, default=4)
    q.set_defaults(f=full)
    o = p.parse_args()
    o.f(o)


if __name__ == "__main__":
    main()
