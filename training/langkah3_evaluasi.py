"""LANGKAH 3 - Evaluasi jujur dengan leave-one-unit-out (LOUO).

Tiap putaran (fold): satu kotak asli (misal U01) DITAHAN sebagai data uji,
model dilatih dari nol pakai semua gambar Gemini + kotak asli lainnya.
Gambar Gemini tidak pernah jadi data uji. Prediksi semua fold digabung -> metrik.

    python training/langkah3_evaluasi.py --model efficientnetb0
    python training/langkah3_evaluasi.py --model efficientnetb0 --fold U01   (satu fold saja)
"""
import argparse, csv, json, time
import numpy as np
from common import OUT, fit, load_data

ap = argparse.ArgumentParser()
ap.add_argument("--model", default="efficientnetb0", choices=["efficientnetb0", "mobilenetv2"])
ap.add_argument("--epochs", type=int, default=15)
ap.add_argument("--threshold", type=float, default=0.5, help="skor >= ini dianggap CACAT")
ap.add_argument("--fold", help="jalankan satu unit saja, misal U01")
a = ap.parse_args()

import tensorflow as tf
x, y, unit, file = load_data()
real_units = sorted(u for u in set(unit.tolist()) if u != "GEN")
folds = [a.fold] if a.fold else real_units
res = OUT / "results" / a.model
res.mkdir(parents=True, exist_ok=True)

t0 = time.time()
for u in folds:
    te = unit == u
    print(f"\n=== Fold {u}: latih {int((~te).sum())} gambar, uji {int(te.sum())} gambar "
          f"(cacat={int(y[te].sum())}, ok={int((1 - y[te]).sum())}) ===")
    m, _ = fit(a.model, x[~te], y[~te], a.epochs, verbose=1)
    p = m.predict(x[te], verbose=0).ravel()
    with open(res / f"fold_{u}.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["file", "unit", "label", "skor_kerusakan_%", "prediksi"])
        for fn, l, s in zip(file[te], y[te], p):
            pred = "cacat" if s >= a.threshold else "ok"
            w.writerow([fn, u, "cacat" if l else "ok", f"{s*100:.1f}", pred])
            print(f"  {'BENAR' if (s >= a.threshold) == l else 'SALAH'}  skor={s*100:5.1f}%  "
                  f"label={'cacat' if l else 'ok':5s}  {fn.split('/')[-1]}")
    print(f"  akurasi fold {u}: {np.mean((p >= a.threshold) == y[te]):.2f}  [{time.time()-t0:.0f} detik]")
    tf.keras.backend.clear_session()

# ---- Gabungkan semua fold yang sudah ada ----
done = [u for u in real_units if (res / f"fold_{u}.csv").exists()]
if len(done) < len(real_units):
    print(f"\nFold selesai: {done}. Sisa: {[u for u in real_units if u not in done]}")
    print("Metrik gabungan dihitung setelah semua fold selesai.")
    raise SystemExit

from sklearn.metrics import (accuracy_score, confusion_matrix, f1_score,
                             precision_score, recall_score, roc_auc_score)
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

rows = []
for u in real_units:
    with open(res / f"fold_{u}.csv", encoding="utf-8") as f:
        rows += list(csv.DictReader(f))
yt = np.array([r["label"] == "cacat" for r in rows], dtype=int)
pt = np.array([float(r["skor_kerusakan_%"]) / 100 for r in rows])
yp = (pt >= a.threshold).astype(int)
cm = confusion_matrix(yt, yp, labels=[0, 1])
metrics = {
    "model": a.model, "epochs": a.epochs, "threshold": a.threshold,
    "evaluasi": "leave-one-unit-out pada foto asli (Gemini hanya untuk train)",
    "n_uji": len(rows),
    "accuracy": round(accuracy_score(yt, yp), 3),
    "precision_cacat": round(precision_score(yt, yp, zero_division=0), 3),
    "recall_cacat": round(recall_score(yt, yp, zero_division=0), 3),
    "f1_cacat": round(f1_score(yt, yp, zero_division=0), 3),
    "roc_auc": round(roc_auc_score(yt, pt), 3),
    "confusion_matrix [[TN,FP],[FN,TP]]": cm.tolist(),
}
print("\n=== HASIL GABUNGAN ===")
print(json.dumps(metrics, indent=2))
(res / "metrics.json").write_text(json.dumps(metrics, indent=2))

fig, ax = plt.subplots(figsize=(4, 4))
ax.imshow(cm, cmap="Blues")
for i in range(2):
    for j in range(2):
        ax.text(j, i, cm[i, j], ha="center", va="center", fontsize=16)
ax.set_xticks([0, 1], ["OK", "CACAT"]); ax.set_yticks([0, 1], ["OK", "CACAT"])
ax.set_xlabel("Prediksi"); ax.set_ylabel("Label asli")
ax.set_title(f"{a.model} (LOUO, foto asli)")
fig.tight_layout(); fig.savefig(res / "confusion_matrix.png", dpi=150)
print(f"Disimpan di {res}")
