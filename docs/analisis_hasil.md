# Analisis Hasil: Dijkstra vs D* Lite 

Satuan pembanding: **ekspansi simpul** = jumlah simpul yang diproses algoritma.
Dijkstra dan D* Lite memakai satuan yang sama (lihat `expansions` / `last_expansions`).
Kolom "step log" tidak dipakai karena satuannya berbeda (Dijkstra = relaksasi edge, D* Lite = ekspansi simpul).

Cara mengulang:

```
python -m scripts.run_regol
python -m scripts.run_benchmark --all -a static_dijkstra
python -m scripts.run_benchmark --all -a dstar_lite
```

## Kasus Regol (gangguan: ruas B-C tertutup pohon tumbang)

| | Pencarian awal | Perbaikan setelah B-C tertutup | Total |
|---|---|---|---|
| Dijkstra | 15 | 19 | 34 |
| D* Lite | 16 | 13 | 29 |

- Pada fase perbaikan D* Lite memproses 13 simpul, Dijkstra 19 (±32% lebih sedikit).
- Total keseluruhan D* Lite 29 vs 34 (±15% lebih sedikit).
- Rute dan bobot identik: A-B-N-O-F-P-G-R-E, 1.943 m, bobot 2330,1.

## Kesimpulan

1. Kedua algoritma menghasilkan rute dan bobot yang sama (diverifikasi terhadap networkx di `tests/test_dijkstra.py` dan `tests/test_dstar_lite.py`).
2. D* Lite lebih hemat pada fase perbaikan karena hanya memperbaiki simpul yang terdampak ruas B-C, bukan mencari ulang dari awal.
3. Selisihnya tidak dramatis: grafnya kecil (22 simpul) dan Dijkstra berhenti begitu mencapai tujuan. Pada pencarian awal D* Lite bahkan sedikit lebih banyak (16 vs 15) karena mencari mundur dari tujuan.
4. Keterbatasan: hanya satu gangguan yang diuji (sesuai kejadian nyata), jadi belum terlihat bagaimana keduanya bersikap pada gangguan berulang atau graf yang lebih besar.
5. Waktu eksekusi (ms) hanya berselisih sepersekian milidetik dan berubah-ubah tiap run, jadi tidak dijadikan dasar kesimpulan.
