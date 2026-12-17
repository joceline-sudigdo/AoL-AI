"""LANGKAH 2 - Siapkan gambar:
  a. putar sesuai EXIF,
  b. POTONG OTOMATIS ke kotak (dicari, diluruskan jadi tegak, dipotong rapat),
  c. ubah ke 224x224, simpan ke cache.
Foto yang kotaknya gagal dideteksi TIDAK dipakai (dicatat di gagal_potong.txt).
Juga membuat:
  - contoh_potong.png      : semua hasil potongan (hijau = dipakai, merah = gagal)
  - contoh_augmentasi.png  : variasi acak yang dilihat model saat latihan

    python training/langkah2_siapkan_gambar.py
"""
import numpy as np
from PIL import Image, ImageDraw, ImageOps
from common import CACHE, DATA, IMG, OUT, SEED, crop_box, load_rows

rows = load_rows()
xs, keep, tiles, gagal = [], [], [], []
for i, r in enumerate(rows, 1):
    im = np.asarray(ImageOps.exif_transpose(Image.open(DATA / r["file_baru"])).convert("RGB"))
    crop, ok = crop_box(im)
    t = Image.fromarray(crop).resize((75, 200))
    ImageDraw.Draw(t).rectangle([0, 0, 74, 199], outline=(0, 190, 0) if ok else (230, 0, 0), width=4)
    tiles.append(t)
    if ok:
        xs.append(np.asarray(Image.fromarray(crop).resize((IMG, IMG), Image.BILINEAR), dtype=np.uint8))
        keep.append(r)
    else:
        gagal.append(r["file_baru"])
    if i % 20 == 0 or i == len(rows):
        print(f"  {i}/{len(rows)} gambar diproses  (gagal potong: {len(gagal)})")

x = np.stack(xs)
y = np.array([1 if r["kelas"] == "cacat" else 0 for r in keep])
unit = np.array([r["unit"] for r in keep])
nama = np.array([r["file_baru"] for r in keep])
np.savez_compressed(CACHE, x=x, y=y, unit=unit, nama_file=nama)
(OUT / "gagal_potong.txt").write_text("\n".join(gagal), encoding="utf-8")

print(f"\nTersimpan: {CACHE}  bentuk={x.shape}")
print(f"Dipakai {len(keep)} gambar, dibuang {len(gagal)} (daftar di gagal_potong.txt)")
for u in sorted(set(unit.tolist())):
    print(f"  {u:4s} ok={int(((unit == u) & (y == 0)).sum()):3d}  cacat={int(((unit == u) & (y == 1)).sum()):3d}")

# Lembar hasil potong
cols = 20
sheet = Image.new("RGB", (cols * 77, ((len(tiles) + cols - 1) // cols) * 202), "white")
for k, t in enumerate(tiles):
    sheet.paste(t, ((k % cols) * 77, (k // cols) * 202))
sheet.save(OUT / "contoh_potong.png")
print(f"Hasil potong: {OUT / 'contoh_potong.png'}")

# Contoh augmentasi: 1 gambar + 7 versi acak
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import tensorflow as tf
from common import make_augmentation

tf.keras.utils.set_random_seed(SEED)
aug = make_augmentation()
contoh = x[np.where(unit != "GEN")[0][0]]
fig, axs = plt.subplots(2, 4, figsize=(10, 5))
for k, ax in enumerate(axs.ravel()):
    img = contoh if k == 0 else aug(contoh[None].astype("float32"), training=True)[0].numpy()
    ax.imshow(np.clip(img, 0, 255).astype("uint8")); ax.axis("off")
    ax.set_title("asli (sudah dipotong)" if k == 0 else f"augmentasi {k}", fontsize=9)
fig.tight_layout(); fig.savefig(OUT / "contoh_augmentasi.png", dpi=120)
print(f"Contoh augmentasi: {OUT / 'contoh_augmentasi.png'}")
