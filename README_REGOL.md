# Tubes Matdis - Kasus 3: Pohon Tumbang (Path Finding), Kelas D

Proyek ini = starter kit dosen + tambahan dari kelompok. Yang ditambahkan:

| File | Isi |
|---|---|
| `cases/scenarios/case_03_pohon_tumbang_regol.yaml` | Graf Regol: 22 node (A-V), edge dua arah, bobot = jarak (m) x faktor kepadatan, event pohon tumbang di B->C |
| `algorithms/pathfinding/dstar_lite.py` | Algoritma advance: **D\* Lite** (incremental repair), terdaftar sebagai `dstar_lite` |
| `scripts/run_regol.py` | Pipeline: jalankan Dijkstra vs D\* Lite, cetak perbandingan (ekspansi simpul, waktu) |
| `scripts/visualisasi.py` | Fungsi gambar graf murni (titik dan garis, tanpa peta): `LAYOUT`, `draw()` |
| `docs/analisis_hasil.md` | Hasil benchmark dan analisis Dijkstra vs D\* Lite |
| `tests/test_dstar_lite.py` | Tes: audit scaffolding, rute yang diharapkan, D\* Lite = Dijkstra di semua skenario pathfinding |
| `tests/test_dijkstra.py`, `tests/test_scenario_loader.py` | Disesuaikan ke kasus Regol; bobot diperiksa terhadap YAML (jarak x faktor) dan networkx, tanpa angka tetap, jadi tidak patah saat bobot diperbarui |
| `assets/peta_regol.png` | Peta latar (screenshot Google Maps), opsional, hanya dipakai oleh `--peta` |
| `scripts/peta_osm.py`, `data/koordinat_node.csv` | Peta latar asli (tile OpenStreetMap) untuk `--osm`; koordinat node diisi di CSV |
| `tests/test_peta_osm.py` | Tes perhitungan koordinat dan penyusunan tile (tanpa internet) |
| `requirements.txt` | Ditambah `matplotlib` |

## Cara menjalankan (PowerShell, dari folder proyek)

```
pip install -r requirements.txt
python -m scripts.run_regol --show      # tampilkan gambar + tabel perbandingan
python -m scripts.run_regol             # hanya simpan gambar ke folder output/
python -m scripts.run_regol --peta      # + gambar graf di atas screenshot peta (output/*_peta.png)
python -m scripts.run_regol --osm       # + gambar graf di atas peta OpenStreetMap asli (output/*_osm.png), lihat bagian di bawah
python -m scripts.run_simulation cases/scenarios/case_03_pohon_tumbang_regol.yaml            # runner bawaan dosen (Dijkstra)
python -m scripts.run_simulation cases/scenarios/case_03_pohon_tumbang_regol.yaml -a dstar_lite   # runner bawaan dosen (D* Lite)
python -m scripts.run_benchmark cases/scenarios/case_03_pohon_tumbang_regol.yaml -a dstar_lite
pytest
```

## Hasil

- Normal: A-B-C-D-E, bobot 1601,6 (jarak 1430 m x faktor 1,12)
- Pohon tumbang di B-C: A-B-N-O-F-P-G-R-E, bobot 2330,06 (jarak 1943 m)

## Catatan

- ID node berupa huruf. Di YAML, huruf `N` HARUS diberi kutip (`'N'`) karena `N`/`Y` dibaca sebagai boolean.
- Bobot = jarak (m) x faktor kepadatan; faktor = waktu tempuh jam sibuk / waktu tempuh lancar. Sumber tiap edge ada di kolom `sumber_faktor` di YAML: koridor utama 1,12 dan koridor timur 1,57 (data Google Maps), jalur barat non-gang 1,12 (asumsi: pendekatan koridor utama), gang 1,5 (angka sementara, menunggu data regulasi lebar jalan). File data dan screenshot buktinya belum ada di proyek ini.
- Uji sensitivitas (dari perhitungan terpisah): rute terpilih tetap A-B-N-O-F-P-G-R-E untuk faktor gang 1,0 sampai sekitar 5,4.
- Jarak edge adalah perkiraan; ukur ulang bila perlu. Tata letak gambar ada di `LAYOUT` dalam `scripts/visualisasi.py` dan boleh diubah.
- Label node di YAML bersifat perkiraan.
- "Step log" Dijkstra (relaksasi edge) dan D\* Lite (ekspansi simpul) bukan satuan yang identik, jadi pakai sebagai pembanding kasar bersama waktu eksekusi.

## Peta asli (OpenStreetMap) untuk gambar graf

Opsi `--osm` menggambar graf di atas peta jalan sungguhan, bukan screenshot. Syaratnya internet aktif dan koordinat beberapa node.

1. Di Google Maps, klik kanan tepat di titik node, lalu klik angka koordinat di baris paling atas menu (angka itu tersalin otomatis), misalnya `-6.9xxxxx, 107.6xxxxx`.
2. Isi `data/koordinat_node.csv` untuk minimal 2 node, disarankan 3-4 node yang tersebar (A, E, J, G sudah disiapkan barisnya). Satu node = satu baris `node,lat,lon`.
3. Jalankan `python -m scripts.run_regol --osm`. Posisi node lain dihitung dari posisi pixel-nya di YAML.
4. Hasilnya di `output/regol_1_normal_osm.png` dan `output/regol_2_setelah_pohon_tumbang_osm.png`.

Catatan:
- Kalau muncul peringatan "galat rata-rata" yang besar, ada koordinat yang salah klik; ulangi pengambilan koordinatnya.
- Tile diunduh dari server OpenStreetMap dan disimpan di `assets/tiles/` supaya tidak diunduh ulang. Gambar sudah mencantumkan atribusi "(c) OpenStreetMap contributors".
- Garis antar node lurus, bukan mengikuti lekuk jalan.
