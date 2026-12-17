"""Analisis satu foto: potong otomatis -> model -> skor kerusakan + heatmap Grad-CAM.
Memakai ulang kode training (crop_box, ukuran gambar) supaya prosesnya sama persis."""
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "training"))
from common import IMG, crop_box  # noqa: E402

MODEL_PATH = ROOT / "training" / "models" / "efficientnetb0_final.keras"
BACKBONE = "efficientnetb0"


def load_model(path=MODEL_PATH):
    import tensorflow as tf
    return tf.keras.models.load_model(path)


def _gradcam(model, img224):
    """Skor (0-1) dan heatmap (0-1, 224x224) untuk satu gambar uint8 224x224."""
    import tensorflow as tf
    t = tf.convert_to_tensor(img224[None].astype("float32"))
    with tf.GradientTape() as tape:
        feat = None
        for layer in model.layers[1:]:          # layers[0] = Input
            if layer.name == "augmentasi":      # augmentasi hanya untuk training
                continue
            t = layer(t, training=False)
            if layer.name == BACKBONE:
                feat = t
                tape.watch(feat)
        score = t[:, 0]
    grads = tape.gradient(score, feat)[0]
    cam = tf.nn.relu(tf.reduce_sum(feat[0] * tf.reduce_mean(grads, axis=(0, 1)), axis=-1)).numpy()
    cam = cam / (cam.max() + 1e-8)
    cam = tf.image.resize(cam[..., None], (IMG, IMG)).numpy()[..., 0]
    return float(score[0]), cam


def overlay(img224, cam, alpha=0.45):
    """Tempel heatmap (colormap jet) di atas gambar."""
    import matplotlib
    rgb = matplotlib.colormaps["jet"](cam)[..., :3] * 255
    return (img224 * (1 - alpha) + rgb * alpha).clip(0, 255).astype(np.uint8)


def analyze(model, img_rgb):
    """img_rgb: array uint8 (H, W, 3).
    Mengembalikan dict: terdeteksi, crop (224x224), skor (0-100), heatmap (gambar overlay)."""
    from PIL import Image
    crop, ok = crop_box(img_rgb)
    if not ok:
        return {"terdeteksi": False}
    img224 = np.asarray(Image.fromarray(crop).resize((IMG, IMG), Image.BILINEAR), dtype=np.uint8)
    score, cam = _gradcam(model, img224)
    return {"terdeteksi": True, "crop": img224, "skor": score * 100,
            "heatmap": overlay(img224, cam)}
