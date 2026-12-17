"""LANGKAH 5 - Grad-CAM: bagian gambar mana yang membuat model memberi skor kerusakan tinggi?

Merah/kuning = area yang paling mendorong skor "cacat". Kalau yang menyala adalah
noda/sobekan/penyok -> model belajar hal yang benar. Kalau yang menyala pinggiran,
jari, atau latar -> masih ada jalan pintas.

Catatan: model final dilatih dengan SEMUA gambar, jadi gambar di sini sudah pernah
dilihat model. Ini untuk memeriksa "apa yang dilihat", bukan untuk mengukur akurasi.

    python training/langkah5_gradcam.py --model efficientnetb0
"""
import argparse
import numpy as np
from common import OUT, load_data

ap = argparse.ArgumentParser()
ap.add_argument("--model", default="efficientnetb0", choices=["efficientnetb0", "mobilenetv2"])
ap.add_argument("--n_gen", type=int, default=6, help="jumlah contoh gambar Gemini cacat")
a = ap.parse_args()

import tensorflow as tf
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

model = tf.keras.models.load_model(OUT / "models" / f"{a.model}_final.keras")
base_name = a.model  # nama layer backbone di dalam model


def gradcam(img):
    """Kembalikan (skor, heatmap 0-1 ukuran 224x224) untuk satu gambar uint8."""
    t = tf.convert_to_tensor(img[None].astype("float32"))
    with tf.GradientTape() as tape:
        feat = None
        for layer in model.layers[1:]:          # layers[0] = Input
            if layer.name == "augmentasi":      # augmentasi tidak dipakai saat prediksi
                continue
            t = layer(t, training=False)
            if layer.name == base_name:
                feat = t
                tape.watch(feat)
        score = t[:, 0]
    grads = tape.gradient(score, feat)[0]                # (7,7,C)
    w = tf.reduce_mean(grads, axis=(0, 1))               # bobot tiap channel
    cam = tf.nn.relu(tf.reduce_sum(feat[0] * w, axis=-1)).numpy()
    cam = cam / (cam.max() + 1e-8)
    cam = tf.image.resize(cam[..., None], img.shape[:2], method="bilinear").numpy()[..., 0]
    return float(score[0]), cam


x, y, unit, nama = load_data()
idx = list(np.where(unit != "GEN")[0])                   # semua foto asli
gen_cacat = np.where((unit == "GEN") & (y == 1))[0]
rng = np.random.default_rng(0)
idx += list(rng.choice(gen_cacat, size=min(a.n_gen, len(gen_cacat)), replace=False))

cols = 6
rows = int(np.ceil(len(idx) / cols)) * 2
fig, axs = plt.subplots(rows, cols, figsize=(cols * 2.2, rows * 2.4))
for ax in axs.ravel():
    ax.axis("off")
for k, i in enumerate(idx):
    s, cam = gradcam(x[i])
    r, c = (k // cols) * 2, k % cols
    label = "cacat" if y[i] else "ok"
    axs[r, c].imshow(x[i])
    axs[r, c].set_title(f"{unit[i]} {label}\nskor {s*100:.0f}%", fontsize=8)
    axs[r + 1, c].imshow(x[i])
    axs[r + 1, c].imshow(cam, cmap="jet", alpha=0.45)
    print(f"  {unit[i]}  label={label:5s}  skor={s*100:5.1f}%  {nama[i].split('/')[-1]}")

fig.suptitle(f"Grad-CAM {a.model} (atas: gambar, bawah: heatmap)", fontsize=10)
fig.tight_layout(rect=[0, 0, 1, 0.97])
res = OUT / "results" / a.model
res.mkdir(parents=True, exist_ok=True)
fig.savefig(res / "gradcam.png", dpi=130)
print(f"\nTersimpan: {res / 'gradcam.png'}")
