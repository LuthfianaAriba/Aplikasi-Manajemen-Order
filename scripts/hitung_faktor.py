"""Hitung faktor kepadatan dari data/gmaps_waktu_tempuh.csv dan cocokkan dengan YAML.

Faktor = rata-rata nilai tengah menit jam sibuk / rata-rata nilai tengah menit jam lancar.
Baris yang menitnya masih kosong dilaporkan sebagai "belum ada data".

Pemakaian (dari root proyek):
    python -m scripts.hitung_faktor
"""
import csv

from cases.scenario_loader import ScenarioLoader
from config.settings import BASE_DIR, DEFAULT_YAML_SCENARIO

SUMBER = {"utama": "data_gmaps_koridor_utama", "timur": "data_gmaps_koridor_timur"}


def main():
    with open(BASE_DIR / "data" / "gmaps_waktu_tempuh.csv", encoding="utf-8-sig", newline="") as f:
        data = list(csv.DictReader(f))
    edges = ScenarioLoader(DEFAULT_YAML_SCENARIO).data["edges"]

    for koridor, sumber in SUMBER.items():
        model = next(e["faktor_kepadatan"] for e in edges if e["sumber_faktor"] == sumber)
        rata = {}
        for waktu in ("sibuk", "lancar"):
            tengah = [
                (float(b["menit_min"]) + float(b["menit_maks"])) / 2
                for b in data
                if b["koridor"] == koridor and b["waktu"] == waktu and b["menit_min"] and b["menit_maks"]
            ]
            if tengah:
                rata[waktu] = sum(tengah) / len(tengah)
        if len(rata) < 2:
            print(f"Koridor {koridor}: YAML {model} (belum ada data waktu tempuh)")
            continue
        sibuk, lancar = rata["sibuk"], rata["lancar"]
        faktor = sibuk / lancar
        status = "cocok" if round(faktor, 2) == model else "BEDA"
        print(f"Koridor {koridor}: {sibuk:.3f} / {lancar:.3f} = {faktor:.2f} (YAML {model}: {status})")


if __name__ == "__main__":
    main()