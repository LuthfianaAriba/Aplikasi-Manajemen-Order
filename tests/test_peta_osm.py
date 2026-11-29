import io
import math

import pytest
from PIL import Image

from scripts import peta_osm as po


def test_mercator_roundtrip():
    lat, lon = -6.9367, 107.6165
    assert po.from_mercator(*po.to_mercator(lat, lon)) == pytest.approx((lat, lon), abs=1e-9)


def test_fit_similarity_recovers_transform():
    s, tx, ty = 2.5, 11957000.0, -774000.0
    pixels = {"A": (277, 531), "E": (185, 70), "J": (541, 243), "G": (80, 300)}
    latlons = {n: po.from_mercator(s * x + tx, -s * y + ty) for n, (x, y) in pixels.items()}
    got = po.fit_similarity(pixels, {k: latlons[k] for k in ("A", "E", "J")})
    assert got[0] == pytest.approx(s, rel=1e-6)
    assert got[3] < 1e-3  # galat ~0 untuk data sintetis
    out, _ = po.node_mercator(pixels, {k: latlons[k] for k in ("A", "E", "J")})
    gx, gy = out["G"]
    assert gx == pytest.approx(s * 80 + tx, abs=1e-3) and gy == pytest.approx(-s * 300 + ty, abs=1e-3)


def test_fit_butuh_minimal_dua_node():
    with pytest.raises(ValueError):
        po.fit_similarity({"A": (1, 1)}, {"A": (-6.9, 107.6)})


def test_basemap_menutup_semua_titik_dengan_tile_palsu():
    pts = [po.to_mercator(-6.9330, 107.6100), po.to_mercator(-6.9440, 107.6230)]
    buf = io.BytesIO()
    Image.new("RGB", (256, 256), (200, 200, 200)).save(buf, "PNG")
    img, (left, right, bottom, top) = po.get_basemap(pts, fetcher=lambda z, x, y: buf.getvalue())
    assert img.shape[0] % 256 == 0 and img.shape[1] % 256 == 0
    for x, y in pts:
        assert left <= x <= right and bottom <= y <= top
