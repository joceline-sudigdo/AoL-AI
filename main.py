"""Backend FastAPI untuk deployment Vercel (Inspeksi Kemasan Dental Kit).

Memakai ulang pipeline yang sama dengan training & aplikasi Streamlit:
- crop_box() dan IMG dari training/common.py
- model EfficientNetB0 di training/models/efficientnetb0_final.keras
"""
import base64
import io
import os
import sys
from pathlib import Path

os.environ.setdefault("TF_CPP_MIN_LOG_LEVEL", "2")

import cv2
import numpy as np
from fastapi import FastAPI, File, HTTPException, UploadFile
from fastapi.responses import FileResponse, JSONResponse
from PIL import Image, ImageOps

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT / "training"))
from common import IMG, crop_box  # noqa: E402

MODEL_PATH = ROOT / "training" / "models" / "efficientnetb0_final.keras"
BACKBONE = "efficientnetb0"
INDEX_HTML = ROOT / "public" / "index.html"

app = FastAPI(title="AoL-AI — Inspeksi Kemasan Dental Kit")

_model = None


def get_model():
    global _model
    if _model is None:
        import tensorflow as tf
        _model = tf.keras.models.load_model(MODEL_PATH)
    return _model


def _gradcam(model, img224):
    """Skor (0-1) dan heatmap (0-1, 224x224) untuk satu gambar uint8 224x224."""
    import tensorflow as tf
    t = tf.convert_to_tensor(img224[None].astype("float32"))
    with tf.GradientTape() as tape:
        feat = None
        for layer in model.layers[1:]:
            if layer.name == "augmentasi":
                continue
            t = layer(t, training=False)
            if layer.name == BACKBONE:
                feat = t
                tape.watch(feat)
        score = t[:, 0]
    grads = tape.gradient(score, feat)[0]
    cam = tf.nn.relu(tf.reduce_sum(feat[0] * tf.reduce_mean(grads, axis=(0, 1)), axis=-1)).numpy()
    cam = cam / (cam.max() + 1e-8)
    cam = cv2.resize(cam.astype(np.float32), (IMG, IMG), interpolation=cv2.INTER_LINEAR)
    return float(score[0]), cam


def _overlay_jet(img224, cam, alpha=0.45):
    """Tempel heatmap colormap JET (OpenCV) di atas gambar RGB uint8."""
    cam_u8 = np.clip(cam * 255.0, 0, 255).astype(np.uint8)
    heat_bgr = cv2.applyColorMap(cam_u8, cv2.COLORMAP_JET)
    heat_rgb = cv2.cvtColor(heat_bgr, cv2.COLOR_BGR2RGB).astype(np.float32)
    blended = img224.astype(np.float32) * (1.0 - alpha) + heat_rgb * alpha
    return np.clip(blended, 0, 255).astype(np.uint8)


def _to_data_url(arr_rgb):
    buf = io.BytesIO()
    Image.fromarray(arr_rgb).save(buf, format="PNG")
    b64 = base64.b64encode(buf.getvalue()).decode("ascii")
    return f"data:image/png;base64,{b64}"


@app.get("/")
def index():
    if not INDEX_HTML.exists():
        raise HTTPException(status_code=404, detail="Halaman tidak ditemukan")
    return FileResponse(INDEX_HTML)


@app.get("/api/health")
def health():
    return {
        "status": "ok",
        "model_exists": MODEL_PATH.exists(),
        "model_loaded": _model is not None,
    }


@app.post("/api/analyze")
async def analyze(file: UploadFile = File(...)):
    raw = await file.read()
    if not raw:
        raise HTTPException(status_code=400, detail="File gambar kosong.")
    try:
        pil_img = ImageOps.exif_transpose(Image.open(io.BytesIO(raw))).convert("RGB")
        img = np.asarray(pil_img)
    except Exception:
        raise HTTPException(status_code=400, detail="File bukan gambar yang valid.")

    crop, ok = crop_box(img)
    if not ok:
        return JSONResponse({"terdeteksi": False})

    img224 = np.asarray(Image.fromarray(crop).resize((IMG, IMG), Image.BILINEAR), dtype=np.uint8)
    try:
        model = get_model()
        score, cam = _gradcam(model, img224)
    except Exception as exc:
        print(f"Error saat inferensi: {exc}", file=sys.stderr)
        raise HTTPException(status_code=500, detail="Gagal menganalisis gambar di server.")

    heatmap = _overlay_jet(img224, cam)
    return {
        "terdeteksi": True,
        "skor": round(score * 100.0, 2),
        "crop": _to_data_url(img224),
        "heatmap": _to_data_url(heatmap),
    }
