"""Hitung faktor kepadatan dari data/gmaps_waktu_tempuh.csv dan cocokkan dengan YAML.

Faktor = nilai tengah menit jam sibuk / nilai tengah menit jam lancar.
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
        data = {(b["koridor"], b["waktu"]): b for b in csv.DictReader(f)}
    edges = ScenarioLoader(DEFAULT_YAML_SCENARIO).data["edges"]

    for koridor, sumber in SUMBER.items():
        model = next(e["faktor_kepadatan"] for e in edges if e["sumber_faktor"] == sumber)
        baris = [data[(koridor, w)] for w in ("sibuk", "lancar")]
        if not all(b["menit_min"] and b["menit_maks"] for b in baris):
            print(f"Koridor {koridor}: YAML {model} (belum ada data waktu tempuh)")
            continue
        sibuk, lancar = ((float(b["menit_min"]) + float(b["menit_maks"])) / 2 for b in baris)
        for b in baris:
            if not b["bukti"] or not (BASE_DIR / b["bukti"]).is_file():
                print(f"[PERINGATAN] bukti belum ada: {koridor} {b['waktu']}")
        faktor = sibuk / lancar
        status = "cocok" if round(faktor, 2) == model else "BEDA"
        print(f"Koridor {koridor}: {sibuk:g} / {lancar:g} = {faktor:.2f} (YAML {model}: {status})")


if __name__ == "__main__":
    main()
