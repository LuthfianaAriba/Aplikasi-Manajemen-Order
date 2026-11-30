"""Hitung faktor kepadatan dari data/gmaps_waktu_tempuh.csv dan cocokkan dengan YAML.

Faktor = nilai tengah menit jam sibuk / nilai tengah menit jam lancar.
Data: perkiraan tipikal Google Maps (Senin 30 Nov 2026, motor, diakses 29 Nov 2026).

Pemakaian (dari root proyek):
    python -m scripts.hitung_faktor
"""
import csv

from cases.scenario_loader import ScenarioLoader
from config.settings import BASE_DIR, DEFAULT_YAML_SCENARIO

SUMBER = {"utama": "data_gmaps_koridor_utama", "timur": "data_gmaps_koridor_timur"}


def main():
    with open(BASE_DIR / "data" / "gmaps_waktu_tempuh.csv", encoding="utf-8-sig", newline="") as f:
        data = {(b["koridor"], b["waktu"]): b for b in csv.DictReader(f)}
    edges = ScenarioLoader(DEFAULT_YAML_SCENARIO).data["edges"]

    for koridor, sumber in SUMBER.items():
        tengah = {}
        for waktu in ("sibuk", "lancar"):
            b = data[(koridor, waktu)]
            tengah[waktu] = (float(b["menit_min"]) + float(b["menit_maks"])) / 2
            if not (BASE_DIR / b["bukti"]).is_file():
                print(f"[PERINGATAN] bukti belum ada: {b['bukti']}")
        faktor = tengah["sibuk"] / tengah["lancar"]
        model = next(e["faktor_kepadatan"] for e in edges if e["sumber_faktor"] == sumber)
        status = "cocok" if round(faktor, 2) == model else "BEDA"
        print(f"Koridor {koridor}: {tengah['sibuk']:g} / {tengah['lancar']:g} = "
              f"{faktor:.2f} (YAML {model}: {status})")


if __name__ == "__main__":
    main()
