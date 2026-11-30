"""Jalankan kasus Pohon Tumbang Regol: bandingkan Dijkstra vs D* Lite dan gambar graf (titik dan garis).

Pemakaian (dari root proyek):
    python -m scripts.run_regol            # simpan gambar ke output/ saja
    python -m scripts.run_regol --show     # + tampilkan jendela gambar
    python -m scripts.run_regol --peta     # + versi di atas peta (assets/peta_regol.png)
    python -m scripts.run_regol --osm      # + versi di atas peta OpenStreetMap asli (lihat README_REGOL.md)
"""
import argparse
import time
from pathlib import Path

import matplotlib

from algorithms.registry import AlgorithmRegistry
import algorithms  # noqa: F401  (mendaftarkan semua algoritma)
from cases.scenario_loader import ScenarioLoader
from config.settings import BASE_DIR, OUTPUT_DIR
from scripts.visualisasi import LAYOUT, draw, jarak_total, load_extra

YAML_PATH = BASE_DIR / "cases" / "scenarios" / "case_03_pohon_tumbang_regol.yaml"
MAP_PATH = BASE_DIR / "assets" / "peta_regol.png"  # opsional, hanya untuk --peta


def run_algorithm(key):
    loader = ScenarioLoader(YAML_PATH)
    plan = loader.get_execution_plan()
    solver = AlgorithmRegistry.create(key, loader.build_graph_model())
    start, goal = plan["start_node"], plan["goal_node"]

    t0 = time.perf_counter()
    path1, cost1 = solver.run(start, goal)
    ms1 = (time.perf_counter() - t0) * 1000
    steps1 = solver.step_count
    exp1 = solver.last_expansions

    event = plan["events"][0]
    edge = tuple(event["target_edge"])
    t0 = time.perf_counter()
    path2, cost2 = solver.handle_dynamic_event(
        {"edge": edge, "new_weight": event["new_weight"], "start": start, "goal": goal}
    )
    ms2 = (time.perf_counter() - t0) * 1000
    return {
        "key": key, "solver": solver, "edge": edge, "event": event,
        "path1": path1, "cost1": cost1, "steps1": steps1, "exp1": exp1, "ms1": ms1,
        "path2": path2, "cost2": cost2, "steps2": solver.step_count - steps1, "exp2": solver.last_expansions, "ms2": ms2,
    }



def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--show", action="store_true", help="tampilkan jendela gambar")
    parser.add_argument("--peta", action="store_true",
                        help="gambar juga di atas peta (assets/peta_regol.png), disimpan sebagai *_peta.png")
    parser.add_argument("--osm", action="store_true",
                        help="gambar di atas peta OpenStreetMap asli (butuh internet + data/koordinat_node.csv), "
                             "disimpan sebagai *_osm.png")
    args = parser.parse_args()
    if not args.show:
        matplotlib.use("Agg")

    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    loader = ScenarioLoader(YAML_PATH)
    meta = loader.get_metadata()
    print(f"=== {meta['title']} ===")

    results = [run_algorithm("static_dijkstra"), run_algorithm("dstar_lite")]
    graph = loader.build_graph_model().nx_graph
    pixel, jarak, faktor = load_extra(loader.data)

    for r in results:
        name = r["solver"].__class__.__name__
        print(f"\n[{name}]")
        print(f"  Rute awal : {' -> '.join(r['path1'])}")
        print(f"  Bobot     : {r['cost1']:.1f}   Jarak: {jarak_total(jarak, r['path1'])} m")
        print(f"  Event     : {r['event']['description']}")
        print(f"  Rute baru : {' -> '.join(r['path2'])}")
        print(f"  Bobot     : {r['cost2']:.1f}   Jarak: {jarak_total(jarak, r['path2'])} m")

    print("\n=== PERBANDINGAN (fase setelah pohon tumbang) ===")
    print(f"{'Algoritma':<16}{'Ekspansi simpul':>17}{'Step log':>10}{'Waktu (ms)':>13}   Rute baru")
    for r in results:
        print(f"{r['solver'].__class__.__name__:<16}{r['exp2']:>17}{r['steps2']:>10}{r['ms2']:>13.3f}   "
              f"{' -> '.join(r['path2'])}")
    d, s = results
    print(f"\nEkspansi simpul = jumlah simpul yang diproses algoritma; satuannya sama untuk keduanya, "
          f"jadi inilah pembanding utama.")
    if d["exp2"]:
        hemat = (1 - s["exp2"] / d["exp2"]) * 100
        print(f"D* Lite memproses {s['exp2']} simpul vs Dijkstra {d['exp2']} simpul pada perbaikan rute "
              f"({hemat:.0f}% lebih sedikit).")
    print(f"Total pencarian awal + perbaikan: Dijkstra {d['solver'].expansions}, "
          f"D* Lite {s['solver'].expansions} simpul.")
    print("Catatan: 'step log' tidak setara (Dijkstra = relaksasi edge, D* Lite = ekspansi simpul); "
          "waktu (ms) di graf sekecil ini terlalu kecil untuk dijadikan kesimpulan.")

    base = results[0]
    draw("Kondisi normal - rute terpendek A ke E (Dijkstra)", base["path1"], None,
         graph, LAYOUT, jarak, faktor, OUTPUT_DIR / "regol_1_normal.png", args.show)
    draw("Pohon tumbang di ruas B-C - rute baru", base["path2"], base["edge"],
         graph, LAYOUT, jarak, faktor, OUTPUT_DIR / "regol_2_setelah_pohon_tumbang.png", args.show)
    if args.peta:
        if MAP_PATH.exists():
            import matplotlib.image as mpimg
            bg = mpimg.imread(MAP_PATH)
            draw("Kondisi normal - rute terpendek A ke E (di atas peta)", base["path1"], None,
                 graph, pixel, jarak, faktor, OUTPUT_DIR / "regol_1_normal_peta.png", args.show, bg)
            draw("Pohon tumbang di ruas B-C - rute baru (di atas peta)", base["path2"], base["edge"],
                 graph, pixel, jarak, faktor, OUTPUT_DIR / "regol_2_setelah_pohon_tumbang_peta.png",
                 args.show, bg)
        else:
            print(f"[PERINGATAN] {MAP_PATH} tidak ditemukan, gambar versi peta dilewati.")
    if args.osm:
        try:
            from scripts import peta_osm
            ll = peta_osm.read_koordinat_csv(BASE_DIR / "data" / "koordinat_node.csv")
            mpx, rms = peta_osm.node_mercator(pixel, ll)
            if rms > 40:
                print(f"[PERINGATAN] Koordinat yang kamu isi tidak konsisten (galat rata-rata {rms:.0f} m). "
                      "Cek lagi lat/lon di data/koordinat_node.csv.")
            bg, ext = peta_osm.get_basemap(list(mpx.values()), cache_dir=BASE_DIR / "assets" / "tiles")
        except (ValueError, RuntimeError) as exc:
            print(f"[PERINGATAN] Peta OSM dilewati: {exc}")
        else:
            draw("Kondisi normal - rute terpendek A ke E (peta OpenStreetMap)", base["path1"], None,
                 graph, mpx, jarak, faktor, OUTPUT_DIR / "regol_1_normal_osm.png", args.show, bg, ext)
            draw("Pohon tumbang di ruas B-C - rute baru (peta OpenStreetMap)", base["path2"],
                 base["edge"], graph, mpx, jarak, faktor,
                 OUTPUT_DIR / "regol_2_setelah_pohon_tumbang_osm.png", args.show, bg, ext)
    print(f"\nGambar tersimpan di: {OUTPUT_DIR}")


if __name__ == "__main__":
    main()
