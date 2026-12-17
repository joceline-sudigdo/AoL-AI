"""Membuat gambar ringkas untuk laporan dari hasil langkah 1-5.
Output: training/laporan_gambar/gambar1_potong.png, gambar2_skor.png, gambar3_gradcam.png

    python training/buat_gambar_laporan.py
"""
import csv
import numpy as np
from PIL import Image, ImageOps
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from common import DATA, IMG, OUT, crop_box, load_data

DIR = OUT / "laporan_gambar"
DIR.mkdir(exist_ok=True)
INK, INK2 = "#191919", "#666666"
C_OK, C_CACAT = "#257de0", "#f47230"   # slot kategorikal 1 & 2
plt.rcParams.update({"font.size": 9, "text.color": INK, "axes.labelcolor": INK2,
                     "xtick.color": INK2, "ytick.color": INK2, "axes.edgecolor": "#cccccc"})

# ---------- Gambar 1: sebelum & sesudah potong otomatis ----------
contoh = [("packaging/cacat/packaging_dentalkit-putih_U02_atas-meja_08.jpg", "Foto asli, cacat (U02)"),
          ("packaging/ok/packaging_dentalkit-putih_U01_atas-meja_06.jpg", "Foto asli, OK (U01)"),
          ("packaging/cacat/packaging_dentalkit-putih_GEN_atas-meja_29_L2.jpg", "Gemini, cacat L2")]
fig, axs = plt.subplots(2, 3, figsize=(7, 5.2), gridspec_kw={"height_ratios": [1.3, 1]})
for c, (f, judul) in enumerate(contoh):
    im = np.asarray(ImageOps.exif_transpose(Image.open(DATA / f)).convert("RGB"))
    crop, _ = crop_box(im)
    axs[0, c].imshow(im); axs[0, c].set_title(judul, fontsize=9)
    axs[1, c].imshow(np.asarray(Image.fromarray(crop).resize((IMG, IMG))))
for ax in axs.ravel():
    ax.set_xticks([]); ax.set_yticks([])
axs[0, 0].set_ylabel("Sebelum (foto utuh)", fontsize=9)
axs[1, 0].set_ylabel("Sesudah dipotong\n(224 x 224 piksel)", fontsize=9)
fig.tight_layout(); fig.savefig(DIR / "gambar1_potong.png", dpi=200); plt.close(fig)

# ---------- Gambar 2: sebaran skor kerusakan per percobaan ----------
exps = [("efficientnetb0_baseline_3varian", "P1: 3 varian,\ntanpa potong"),
        ("efficientnetb0_putih_tanpa_potong", "P2: putih saja,\ntanpa potong"),
        ("efficientnetb0", "P3: putih saja,\ndipotong otomatis")]
fig, ax = plt.subplots(figsize=(7, 3.6))
rng = np.random.default_rng(0)
for i, (folder, _) in enumerate(exps):
    rows = []
    for p in sorted((OUT / "results" / folder).glob("fold_*.csv")):
        rows += list(csv.DictReader(open(p, encoding="utf-8")))
    for lab, col, mk, dx in (("ok", C_OK, "o", -0.14), ("cacat", C_CACAT, "^", 0.14)):
        s = np.array([float(r["skor_kerusakan_%"]) for r in rows if r["label"] == lab])
        ax.scatter(i + dx + rng.uniform(-0.07, 0.07, len(s)), s, s=30, c=col, marker=mk,
                   edgecolors="white", linewidths=1, zorder=3,
                   label=("Label OK" if lab == "ok" else "Label cacat") if i == 0 else None)
ax.axhline(50, color=INK2, lw=1, ls="--", zorder=1)
ax.text(2.45, 51.5, "ambang 50%", color=INK2, fontsize=8, ha="right")
ax.set_xticks(range(3), [e[1] for e in exps])
ax.set_ylabel("Skor kerusakan (%)"); ax.set_ylim(0, 100); ax.set_xlim(-0.5, 2.5)
ax.grid(axis="y", color="#eeeeee", zorder=0)
for sp in ("top", "right"):
    ax.spines[sp].set_visible(False)
ax.legend(loc="lower left", frameon=False, ncol=2)
fig.tight_layout(); fig.savefig(DIR / "gambar2_skor.png", dpi=200); plt.close(fig)

# ---------- Gambar 3: Grad-CAM ringkas ----------
import tensorflow as tf
model = tf.keras.models.load_model(OUT / "models" / "efficientnetb0_final.keras")


def gradcam(img):
    t = tf.convert_to_tensor(img[None].astype("float32"))
    with tf.GradientTape() as tape:
        for layer in model.layers[1:]:
            if layer.name == "augmentasi":
                continue
            t = layer(t, training=False)
            if layer.name == "efficientnetb0":
                feat = t
                tape.watch(feat)
        score = t[:, 0]
    g = tape.gradient(score, feat)[0]
    cam = tf.nn.relu(tf.reduce_sum(feat[0] * tf.reduce_mean(g, axis=(0, 1)), axis=-1)).numpy()
    cam = tf.image.resize((cam / (cam.max() + 1e-8))[..., None], img.shape[:2]).numpy()[..., 0]
    return float(score[0]), cam


x, y, unit, nama = load_data()
pilih = ["U02_atas-meja_08", "GEN_atas-meja_29_L2", "GEN_atas-meja_31_L2", "U01_depan_05", "U01_atas-meja_07"]
idx = [int(np.where([p in n for n in nama])[0][0]) for p in pilih]
fig, axs = plt.subplots(2, len(idx), figsize=(8, 3.9))
for c, i in enumerate(idx):
    s, cam = gradcam(x[i])
    lab = "cacat" if y[i] else "OK"
    sumber = "Gemini" if unit[i] == "GEN" else f"Asli {unit[i]}"
    axs[0, c].imshow(x[i]); axs[0, c].set_title(f"{sumber}, {lab}\nskor {s*100:.0f}%", fontsize=8)
    axs[1, c].imshow(x[i]); axs[1, c].imshow(cam, cmap="jet", alpha=0.45)
for ax in axs.ravel():
    ax.set_xticks([]); ax.set_yticks([])
axs[0, 0].set_ylabel("Gambar", fontsize=9); axs[1, 0].set_ylabel("Heatmap", fontsize=9)
fig.tight_layout(); fig.savefig(DIR / "gambar3_gradcam.png", dpi=200); plt.close(fig)
print("Tersimpan di", DIR)
