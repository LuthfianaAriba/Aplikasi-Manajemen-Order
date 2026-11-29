"""Peta latar asli (tile OpenStreetMap) untuk gambar graf Regol.

Cara kerja singkat:
1. Kamu isi koordinat lintang-bujur (lat, lon) beberapa node di data/koordinat_node.csv
   (minimal 2 node, disarankan 3-4 node yang tersebar: A, E, J, G).
2. Posisi node lain dihitung dari posisi pixel-nya di YAML (screenshot hanya dipakai sebagai
   acuan posisi relatif, TIDAK ditampilkan).
3. Tile peta OpenStreetMap diunduh (butuh internet, disimpan di assets/tiles/ sebagai cache)
   lalu disusun jadi gambar latar.

Peta: (c) OpenStreetMap contributors (https://www.openstreetmap.org/copyright)
"""
import csv
import io
import math
import urllib.request
from pathlib import Path

import numpy as np

R = 6378137.0
TILE_PX = 256
USER_AGENT = "matdis-tubes-regol/1.0 (tugas kuliah POLBAN)"
TILE_URL = "https://tile.openstreetmap.org/{z}/{x}/{y}.png"


# ---------------------------------------------------------------- koordinat
def to_mercator(lat, lon):
    x = R * math.radians(lon)
    y = R * math.log(math.tan(math.pi / 4 + math.radians(lat) / 2))
    return x, y


def from_mercator(x, y):
    lon = math.degrees(x / R)
    lat = math.degrees(2 * math.atan(math.exp(y / R)) - math.pi / 2)
    return lat, lon


def read_koordinat_csv(path):
    """Baca data/koordinat_node.csv -> {node: (lat, lon)} (baris kosong dilewati)."""
    out = {}
    path = Path(path)
    if not path.exists():
        return out
    with open(path, encoding="utf-8", newline="") as f:
        for row in csv.DictReader(f):
            lat, lon = (row.get("lat") or "").strip(), (row.get("lon") or "").strip()
            if lat and lon:
                out[row["node"].strip()] = (float(lat.replace(",", ".")), float(lon.replace(",", ".")))
    return out


def fit_similarity(pixels, latlons):
    """Cari transformasi pixel -> mercator: X = s*px + tx ; Y = -s*py + ty.

    Screenshot Google Maps berarah utara-atas dengan skala seragam, jadi 3 parameter cukup.
    Return (s, tx, ty, rms_meter).
    """
    nodes = [n for n in latlons if n in pixels]
    if len(nodes) < 2:
        raise ValueError(
            "Butuh koordinat (lat, lon) minimal 2 node (disarankan 3-4 yang tersebar) "
            "di data/koordinat_node.csv."
        )
    rows, rhs = [], []
    for n in nodes:
        px, py = pixels[n]
        X, Y = to_mercator(*latlons[n])
        rows.append([px, 1, 0]); rhs.append(X)
        rows.append([-py, 0, 1]); rhs.append(Y)
    sol, *_ = np.linalg.lstsq(np.array(rows, float), np.array(rhs, float), rcond=None)
    s, tx, ty = sol
    pred = np.array(rows, float) @ sol
    rms = float(np.sqrt(np.mean((pred - np.array(rhs, float)) ** 2)))
    return float(s), float(tx), float(ty), rms


def node_mercator(pixels, latlons):
    """Posisi mercator semua node: koordinat yang diberikan dipakai apa adanya, sisanya dari fit."""
    s, tx, ty, rms = fit_similarity(pixels, latlons)
    out = {}
    for n, (px, py) in pixels.items():
        out[n] = to_mercator(*latlons[n]) if n in latlons else (s * px + tx, -s * py + ty)
    return out, rms


# --------------------------------------------------------------------- tile
def _tile_size_m(z):
    return 2 * math.pi * R / (2 ** z)


def _tile_index(X, Y, z):
    size = _tile_size_m(z)
    return int((X + math.pi * R) // size), int((math.pi * R - Y) // size)


def choose_zoom(xs, ys, max_tiles=36, max_zoom=18):
    for z in range(max_zoom, 9, -1):
        x0, y1 = _tile_index(min(xs), min(ys), z)
        x1, y0 = _tile_index(max(xs), max(ys), z)
        if (x1 - x0 + 1) * (y1 - y0 + 1) <= max_tiles:
            return z
    return 10


def default_fetcher(cache_dir):
    cache_dir = Path(cache_dir)

    def fetch(z, x, y):
        f = cache_dir / str(z) / str(x) / f"{y}.png"
        if f.exists():
            return f.read_bytes()
        req = urllib.request.Request(TILE_URL.format(z=z, x=x, y=y), headers={"User-Agent": USER_AGENT})
        try:
            with urllib.request.urlopen(req, timeout=20) as resp:
                data = resp.read()
        except Exception as exc:  # jaringan mati, diblokir, dsb.
            raise RuntimeError(
                f"Tidak bisa mengunduh tile peta OpenStreetMap ({exc}). Cek koneksi internet."
            ) from exc
        f.parent.mkdir(parents=True, exist_ok=True)
        f.write_bytes(data)
        return data

    return fetch


def get_basemap(points, margin=0.15, fetcher=None, cache_dir="assets/tiles"):
    """Susun gambar latar dari tile yang menutupi semua titik (mercator).

    Return (array_gambar, (left, right, bottom, top)) dalam meter mercator.
    """
    from PIL import Image

    xs = [p[0] for p in points]
    ys = [p[1] for p in points]
    dx, dy = (max(xs) - min(xs)) * margin, (max(ys) - min(ys)) * margin
    xs = [min(xs) - dx, max(xs) + dx]
    ys = [min(ys) - dy, max(ys) + dy]
    z = choose_zoom(xs, ys)
    x0, y1 = _tile_index(xs[0], ys[0], z)
    x1, y0 = _tile_index(xs[1], ys[1], z)
    fetch = fetcher or default_fetcher(cache_dir)

    canvas = Image.new("RGB", ((x1 - x0 + 1) * TILE_PX, (y1 - y0 + 1) * TILE_PX))
    for tx in range(x0, x1 + 1):
        for ty in range(y0, y1 + 1):
            tile = Image.open(io.BytesIO(fetch(z, tx, ty))).convert("RGB")
            canvas.paste(tile, ((tx - x0) * TILE_PX, (ty - y0) * TILE_PX))

    size = _tile_size_m(z)
    left = x0 * size - math.pi * R
    right = (x1 + 1) * size - math.pi * R
    top = math.pi * R - y0 * size
    bottom = math.pi * R - (y1 + 1) * size
    return np.asarray(canvas), (left, right, bottom, top)
