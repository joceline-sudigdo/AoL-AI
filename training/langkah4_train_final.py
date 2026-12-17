"""LANGKAH 4 - Latih model final pakai SEMUA data, lalu simpan untuk dipakai di aplikasi.
Jalankan setelah langkah 3 memuaskan.

    python training/langkah4_train_final.py --model efficientnetb0
"""
import argparse
from common import OUT, fit, load_data

ap = argparse.ArgumentParser()
ap.add_argument("--model", default="efficientnetb0", choices=["efficientnetb0", "mobilenetv2"])
ap.add_argument("--epochs", type=int, default=15)
a = ap.parse_args()

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

x, y, unit, _ = load_data()
print(f"Melatih {a.model} dengan {len(y)} gambar (cacat={int(y.sum())}, ok={int((1-y).sum())})")
m, h = fit(a.model, x, y, a.epochs, verbose=1)

(OUT / "models").mkdir(exist_ok=True)
path = OUT / "models" / f"{a.model}_final.keras"
m.save(path)

res = OUT / "results" / a.model
res.mkdir(parents=True, exist_ok=True)
fig, ax = plt.subplots(figsize=(5, 3))
ax.plot(h.history["loss"], label="loss"); ax.plot(h.history["accuracy"], label="accuracy")
ax.set_xlabel("epoch"); ax.legend(); ax.set_title(f"Kurva training final - {a.model}")
fig.tight_layout(); fig.savefig(res / "kurva_training.png", dpi=150)
print(f"Model tersimpan: {path}")
print(f"Kurva training: {res / 'kurva_training.png'}")
