"""Uji sensitivitas faktor gang: apakah rute pengganti berubah kalau asumsi faktor gang salah?

Faktor gang (1,5) masih asumsi sementara. Skrip ini mengubahnya dari --min sampai --max,
menjalankan skenario pohon tumbang (B-C tertutup) dengan Dijkstra pada tiap nilai, lalu
mencatat rute pengganti dan bobotnya. Faktor ruas lain (hasil data Google Maps dan
pendekatan koridor utama) tidak diubah.

Pemakaian (dari root proyek):
    python -m scripts.sensitivitas                      # faktor gang 1,0 sampai 6,0 langkah 0,1
    python -m scripts.sensitivitas --min 1 --max 8 --step 0.2
Hasil lengkap tersimpan di output/sensitivitas_faktor_gang.csv.
"""
import argparse
import csv

import algorithms  # noqa: F401  (mendaftarkan semua algoritma)
from algorithms.registry import AlgorithmRegistry
from cases.scenario_loader import ScenarioLoader
from config.settings import BASE_DIR, OUTPUT_DIR

YAML_PATH = BASE_DIR / "cases" / "scenarios" / "case_03_pohon_tumbang_regol.yaml"
SUMBER_GANG = "asumsi_sementara_gang"  # nilai kolom sumber_faktor untuk edge gang
FAKTOR_ASUMSI = 1.5


def rute_setelah_gangguan(faktor_gang):
    """Jalankan skenario dengan faktor gang tertentu; kembalikan (rute, bobot, jarak_m)."""
    loader = ScenarioLoader(YAML_PATH)
    jarak = {}
    for e in loader.data["edges"]:
        if e["sumber_faktor"] == SUMBER_GANG:
            e["weight"] = e["jarak_m"] * faktor_gang
        jarak[(e["from"], e["to"])] = e["jarak_m"]

    plan = loader.get_execution_plan()
    start, goal = plan["start_node"], plan["goal_node"]
    solver = AlgorithmRegistry.create("static_dijkstra", loader.build_graph_model())
    solver.run(start, goal)
    ev = plan["events"][0]
    path, cost = solver.handle_dynamic_event(
        {"edge": tuple(ev["target_edge"]), "new_weight": ev["new_weight"], "start": start, "goal": goal}
    )
    return path, cost, sum(jarak[(a, b)] for a, b in zip(path, path[1:]))


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--min", type=float, default=1.0, dest="fmin")
    ap.add_argument("--max", type=float, default=6.0, dest="fmax")
    ap.add_argument("--step", type=float, default=0.1)
    args = ap.parse_args()

    n = int(round((args.fmax - args.fmin) / args.step))
    hasil = []
    for i in range(n + 1):
        f = round(args.fmin + i * args.step, 4)
        path, cost, meter = rute_setelah_gangguan(f)
        hasil.append((f, path, cost, meter))

    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    out = OUTPUT_DIR / "sensitivitas_faktor_gang.csv"
    with open(out, "w", newline="", encoding="utf-8") as fh:
        w = csv.writer(fh)
        w.writerow(["faktor_gang", "rute", "bobot", "jarak_m"])
        for f, path, cost, meter in hasil:
            w.writerow([f, "-".join(path), f"{cost:.2f}", meter])

    # kelompokkan nilai faktor yang menghasilkan rute sama
    grup = []
    for f, path, cost, meter in hasil:
        if grup and grup[-1]["path"] == path:
            grup[-1]["akhir"], grup[-1]["cost_akhir"] = f, cost
        else:
            grup.append({"path": path, "awal": f, "akhir": f, "cost_awal": cost, "cost_akhir": cost})

    print("=== SENSITIVITAS FAKTOR GANG (skenario: B-C tertutup) ===")
    print(f"{'Faktor gang':<16}{'Bobot':<22}Rute pengganti")
    for g in grup:
        print(f"{g['awal']:.1f} s.d. {g['akhir']:.1f}".ljust(16)
              + f"{g['cost_awal']:.1f} s.d. {g['cost_akhir']:.1f}".ljust(22) + " -> ".join(g["path"]))

    if len(grup) == 1:
        print(f"\nRute pengganti TIDAK berubah di seluruh rentang {args.fmin} sampai {args.fmax}.")
    else:
        print(f"\nRute pengganti pertama tetap sama untuk faktor gang {grup[0]['awal']:.1f} sampai "
              f"{grup[0]['akhir']:.1f}, lalu berganti mulai {grup[1]['awal']:.1f}.")
    p0 = next((p for f, p, _, _ in hasil if abs(f - FAKTOR_ASUMSI) < 1e-9), None)
    if p0 is not None:
        stabil = p0 == grup[0]["path"]
        print(f"Asumsi {FAKTOR_ASUMSI} {'berada di dalam' if stabil else 'berada di luar'} rentang rute utama tersebut.")
    print(f"Detail tiap nilai: {out}")


if __name__ == "__main__":
    main()
