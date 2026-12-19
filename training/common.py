"""Fungsi bersama yang dipakai semua langkah training."""
import csv, os
from pathlib import Path

import numpy as np

os.environ.setdefault("TF_CPP_MIN_LOG_LEVEL", "2")
# oneDNN membuat inferensi 1 gambar di CPU ini ~10x lebih lambat (15 dtk vs 0,8 dtk) -> matikan
os.environ.setdefault("TF_ENABLE_ONEDNN_OPTS", "0")

ROOT = Path(__file__).resolve().parent.parent      # folder AoL
DATA = ROOT / "Dataset_berlabel"
OUT = Path(__file__).resolve().parent              # folder training
CACHE = OUT / "cache_224.npz"
IMG = 224
SEED = 42


VARIAN = "dentalkit-putih"  # fokus proyek: kotak Dental Kit putih saja


def load_rows():
    """Ambil baris labels.csv: packaging, varian putih, kelas ok/cacat."""
    with open(DATA / "labels.csv", encoding="utf-8-sig") as f:
        return [r for r in csv.DictReader(f)
                if r["produk"] == "packaging" and r["varian"] == VARIAN
                and r["kelas"] in ("ok", "cacat")]


def crop_box(img_rgb):
    """Cari kotak putih di foto, luruskan (tegak), dan potong supaya kotak memenuhi gambar.

    img_rgb: array uint8 (H, W, 3). Mengembalikan (hasil_rgb, berhasil).
    Cara kerja: area putih = terang DAN tidak berwarna (saturasi rendah, jadi kulit
    tangan tidak ikut). Ambil kontur terbesar -> persegi panjang miring terkecil
    (minAreaRect) -> diluruskan dengan perspective warp, sisi panjang vertikal.
    Kalau deteksi meragukan, kembalikan foto asli dengan berhasil=False.
    """
    import cv2
    h0, w0 = img_rgb.shape[:2]
    s = 800 / max(h0, w0)
    small = cv2.resize(img_rgb, (int(w0 * s), int(h0 * s)), interpolation=cv2.INTER_AREA)
    small = cv2.GaussianBlur(small, (5, 5), 0)
    hsv = cv2.cvtColor(small, cv2.COLOR_RGB2HSV)
    gray = cv2.cvtColor(small, cv2.COLOR_RGB2GRAY)
    lowsat = hsv[..., 1] < 70  # putih/abu: tidak berwarna (kulit & kayu tersaring)

    # Kandidat mask 1: lebih terang dari ambang Otsu (cocok untuk alas gelap)
    thr, _ = cv2.threshold(gray, 0, 255, cv2.THRESH_BINARY + cv2.THRESH_OTSU)
    m1 = (gray > max(thr, 110)) & lowsat
    # Kandidat mask 2: beda warna dari latar (latar ditaksir dari tepi foto) -> alas terang
    lab = cv2.cvtColor(small, cv2.COLOR_RGB2LAB).astype(np.float32)
    b = max(4, int(0.04 * min(lab.shape[:2])))
    border = np.concatenate([lab[:b].reshape(-1, 3), lab[-b:].reshape(-1, 3),
                             lab[:, :b].reshape(-1, 3), lab[:, -b:].reshape(-1, 3)])
    dist = np.linalg.norm(lab - np.median(border, axis=0), axis=2)
    dist8 = np.clip(dist * 4, 0, 255).astype(np.uint8)
    t2, _ = cv2.threshold(dist8, 0, 255, cv2.THRESH_BINARY + cv2.THRESH_OTSU)
    m2 = (dist8 > max(t2, 20)) & lowsat & (gray > 100)

    # Kandidat mask 3: dari garis tepi (Canny) -> untuk kotak putih di alas putih
    e = cv2.Canny(gray, 20, 60)
    e = cv2.dilate(e, np.ones((3, 3), np.uint8), iterations=1)
    cnts3, _ = cv2.findContours(e, cv2.RETR_LIST, cv2.CHAIN_APPROX_SIMPLE)

    # Kumpulkan kandidat kontur (grow = berapa piksel dikembalikan setelah erosi)
    cands = [(c, 0) for c in cnts3]
    k = cv2.getStructuringElement(cv2.MORPH_RECT, (7, 7))
    for m in (m1, m2):
        for erode in (0, 3):  # erosi memutus sambungan tipis kotak-tangan
            mask = m.astype(np.uint8) * 255
            mask = cv2.morphologyEx(mask, cv2.MORPH_OPEN, k)
            mask = cv2.morphologyEx(mask, cv2.MORPH_CLOSE, k, iterations=2)
            if erode:
                mask = cv2.erode(mask, k, iterations=erode)
            cnts, _ = cv2.findContours(mask, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
            cands += [(c, 6 * erode) for c in sorted(cnts, key=cv2.contourArea, reverse=True)[:3]]

    area_img = small.shape[0] * small.shape[1]
    best = None
    for c, grow in cands:
        (cx, cy), (rw, rh), ang = cv2.minAreaRect(c)
        rw, rh = rw + grow, rh + grow
        frac = (rw * rh) / area_img
        aspect = max(rw, rh) / max(1, min(rw, rh))
        fill = cv2.contourArea(c) / max(1, rw * rh)
        if not (0.02 < frac < 0.6 and 2.2 < aspect < 6.5 and fill > 0.8):
            continue
        # isi persegi harus putih & tidak berwarna (bukan meja kayu/bayangan)
        rmask = np.zeros_like(gray)
        cv2.drawContours(rmask, [cv2.boxPoints(((cx, cy), (rw, rh), ang)).astype(np.int32)], -1, 1, -1)
        inside = rmask > 0
        if hsv[..., 1][inside].mean() > 45 or gray[inside].mean() < 120:
            continue
        # harus ada sedikit piksel gelap di dalamnya (tulisan "Dental Kit" / noda),
        # supaya pantulan polos di meja mengkilap tidak dikira kotak
        g_in = gray[inside]
        if np.percentile(g_in, 0.5) > g_in.mean() - 50:
            continue
        score = fill * min(frac, 0.3)
        if best is None or score > best[0]:
            best = (score, ((cx, cy), (rw, rh), ang))
    if best is None:
        return img_rgb, False
    (cx, cy), (rw, rh), ang = best[1]
    # potong rapat mengikuti tepi kotak (margin -1%) supaya warna alas tidak bocor jadi shortcut
    rect = ((cx / s, cy / s), (rw * 0.99 / s, rh * 0.99 / s), ang)
    pts = cv2.boxPoints(rect).astype(np.float32)
    # urutkan sudut supaya sisi p0->p1 adalah sisi panjang (jadi vertikal)
    if np.linalg.norm(pts[1] - pts[0]) < np.linalg.norm(pts[2] - pts[1]):
        pts = np.roll(pts, -1, axis=0)
    h = float(np.linalg.norm(pts[1] - pts[0]))
    w = float(np.linalg.norm(pts[2] - pts[1]))
    dst = np.array([[0, h], [0, 0], [w, 0], [w, h]], dtype=np.float32)
    M = cv2.getPerspectiveTransform(pts, dst)
    out = cv2.warpPerspective(img_rgb, M, (int(w), int(h)), borderMode=cv2.BORDER_REPLICATE)
    out = normalize_lighting(out)
    return out, True


def normalize_lighting(img_rgb):
    """Samakan kecerahan permukaan kotak putih agar model kebal terhadap lampu terang/redup.

    Cara kerja: ubah ke ruang warna LAB, geser kanal L (terang-gelap) supaya median
    permukaan kertas putih selalu berada di target yang sama (205), lalu terapkan
    CLAHE lembut (clipLimit=1.5) untuk meratakan bayangan dan menonjolkan lipatan/penyok
    tanpa menghilangkan noda.
    """
    import cv2
    lab = cv2.cvtColor(img_rgb, cv2.COLOR_RGB2LAB)
    L, a, b = cv2.split(lab)
    h, w = L.shape
    m_y, m_x = max(1, h // 12), max(1, w // 12)
    inner = L[m_y:h - m_y, m_x:w - m_x] if (h > 4 and w > 4) else L
    ref = float(np.percentile(inner, 70))
    if ref > 10.0:
        L_norm = np.clip(L.astype(np.float32) * (205.0 / ref), 0, 255).astype(np.uint8)
    else:
        L_norm = L
    clahe = cv2.createCLAHE(clipLimit=1.5, tileGridSize=(4, 4))
    L_norm = clahe.apply(L_norm)
    return cv2.cvtColor(cv2.merge([L_norm, a, b]), cv2.COLOR_LAB2RGB)


def load_data():
    """Muat hasil langkah 2: gambar 224x224, label (1=cacat), dan unit."""
    if not CACHE.exists():
        raise SystemExit("Cache belum ada. Jalankan dulu: python training/langkah2_siapkan_gambar.py")
    d = np.load(CACHE, allow_pickle=False)
    return d["x"], d["y"], d["unit"], d["nama_file"]


def make_augmentation():
    """Variasi acak saat training: flip, putar sedikit, zoom, terang/gelap, kontras.
    Kotak sudah diluruskan oleh crop_box, jadi rotasi cukup kecil (+-10 derajat);
    flip atas-bawah sudah mewakili kotak yang terbalik."""
    import tensorflow as tf
    return tf.keras.Sequential([
        tf.keras.layers.RandomFlip("horizontal_and_vertical"),
        tf.keras.layers.RandomRotation(0.03, fill_mode="reflect"),
        tf.keras.layers.RandomZoom((-0.1, 0.1), fill_mode="reflect"),
        tf.keras.layers.RandomBrightness(0.25, value_range=(0, 255)),
        tf.keras.layers.RandomContrast(0.25),
    ], name="augmentasi")


def build_model(name):
    import tensorflow as tf
    aug = make_augmentation()
    if name == "efficientnetb0":
        base = tf.keras.applications.EfficientNetB0(include_top=False, weights="imagenet",
                                                    input_shape=(IMG, IMG, 3))
        prep = None  # EfficientNet sudah punya rescaling internal (input 0-255)
    else:
        base = tf.keras.applications.MobileNetV2(include_top=False, weights="imagenet",
                                                 input_shape=(IMG, IMG, 3))
        prep = tf.keras.layers.Rescaling(1 / 127.5, offset=-1, name="preprocess")  # ke [-1,1]
    base.trainable = False  # backbone dibekukan, hanya head yang dilatih
    inp = tf.keras.Input((IMG, IMG, 3))
    t = aug(inp)
    if prep is not None:
        t = prep(t)
    t = base(t, training=False)
    t = tf.keras.layers.GlobalAveragePooling2D()(t)
    t = tf.keras.layers.Dropout(0.3)(t)
    out = tf.keras.layers.Dense(1, activation="sigmoid", name="prob_cacat")(t)
    m = tf.keras.Model(inp, out)
    m.compile(optimizer=tf.keras.optimizers.Adam(1e-3), loss="binary_crossentropy",
              metrics=["accuracy"])
    return m


def class_weight(y):
    """Bobot supaya kelas yang lebih sedikit tidak kalah suara."""
    n, pos = len(y), int(y.sum())
    return {0: n / (2 * (n - pos)), 1: n / (2 * pos)}


def fit(name, x, y, epochs, verbose=1):
    import tensorflow as tf
    tf.keras.utils.set_random_seed(SEED)
    m = build_model(name)
    h = m.fit(x, y, epochs=epochs, batch_size=16, class_weight=class_weight(y),
              shuffle=True, verbose=verbose)
    return m, h
