"""Tes smoke untuk scripts/visualisasi.py: tata letak lengkap, pembaca data, dan gambar berhasil dibuat."""
import matplotlib

matplotlib.use("Agg")  # tanpa jendela, aman dijalankan di mana saja

import pytest

from cases.scenario_loader import ScenarioLoader
from config.settings import CASES_DIR
from scripts.visualisasi import LAYOUT, draw, jarak_total, load_extra

REGOL = CASES_DIR / "case_03_pohon_tumbang_regol.yaml"
PNG_HEADER = b"\x89PNG\r\n\x1a\n"


@pytest.fixture(scope="module")
def kasus():
    loader = ScenarioLoader(REGOL)
    graph = loader.build_graph_model().nx_graph
    pixel, jarak, faktor = load_extra(loader.data)
    return loader, graph, pixel, jarak, faktor


def test_layout_memuat_semua_node(kasus):
    loader, graph, *_ = kasus
    ids = {n["id"] for n in loader.data["nodes"]}
    assert set(LAYOUT) == ids, "LAYOUT harus punya posisi untuk setiap node di YAML (tidak kurang, tidak lebih)"
    assert set(graph.nodes) == ids


def test_layout_tidak_ada_node_bertumpuk():
    assert len(set(LAYOUT.values())) == len(LAYOUT), "ada dua node di posisi yang sama"


def test_load_extra_lengkap(kasus):
    loader, graph, pixel, jarak, faktor = kasus
    assert set(pixel) == set(graph.nodes)
    assert all(len(p) == 2 for p in pixel.values())
    edges = {(u, v) for u, v in graph.edges()}
    assert set(jarak) == edges and set(faktor) == edges
    assert all(j > 0 for j in jarak.values())
    assert all(f > 0 for f in faktor.values())


def test_jarak_total_menjumlahkan_ruas(kasus):
    _, _, _, jarak, _ = kasus
    path = ["A", "B", "C", "D", "E"]
    assert jarak_total(jarak, path) == sum(jarak[(a, b)] for a, b in zip(path, path[1:]))
    assert jarak_total(jarak, ["A"]) == 0


def test_jarak_total_ruas_tidak_ada_menimbulkan_error(kasus):
    _, _, _, jarak, _ = kasus
    with pytest.raises(KeyError):
        jarak_total(jarak, ["A", "E"])  # A dan E tidak bertetangga langsung


@pytest.mark.parametrize("nama, path, blocked", [
    ("normal", ["A", "B", "C", "D", "E"], None),
    ("setelah_pohon_tumbang", ["A", "B", "N", "O", "F", "P", "G", "R", "E"], ("B", "C")),
])
def test_draw_menghasilkan_file_png(kasus, tmp_path, nama, path, blocked):
    _, graph, _, jarak, faktor = kasus
    out = tmp_path / f"{nama}.png"
    draw(f"Tes {nama}", path, blocked, graph, LAYOUT, jarak, faktor, out, show=False)
    assert out.exists() and out.stat().st_size > 1000
    assert out.read_bytes()[:8] == PNG_HEADER
