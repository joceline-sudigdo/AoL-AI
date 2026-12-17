"""LANGKAH 1 - Cek data: berapa gambar per kelas, per sumber, per unit kotak.
Tidak melatih apa pun, hanya membaca labels.csv dan memastikan semua file ada.

    python training/langkah1_cek_data.py
"""
from collections import Counter
from common import DATA, load_rows

rows = load_rows()
print(f"Total gambar packaging (ok/cacat): {len(rows)}\n")

print("Per kelas:")
for k, n in sorted(Counter(r["kelas"] for r in rows).items()):
    print(f"  {k:6s} {n}")

print("\nPer sumber x kelas:")
for (s, k), n in sorted(Counter((r["sumber"], r["kelas"]) for r in rows).items()):
    print(f"  {s:9s} {k:6s} {n}")

print("\nPer unit kotak (GEN = gambar Gemini):")
units = sorted({r["unit"] for r in rows})
for u in units:
    c = Counter(r["kelas"] for r in rows if r["unit"] == u)
    print(f"  {u:4s} ok={c['ok']:3d}  cacat={c['cacat']:3d}")

hilang = [r["file_baru"] for r in rows if not (DATA / r["file_baru"]).exists()]
print(f"\nFile yang tidak ditemukan: {len(hilang)}")
for f in hilang:
    print("  ", f)
