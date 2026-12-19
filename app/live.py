"""Mode live (conveyor): kamera HP mengalir terus, barang yang lewat dianalisis otomatis.

Alur satu barang:
  menunggu barang -> kotak terdeteksi & diam (stabil beberapa frame) -> skor diambil dari
  beberapa frame (median, mengurangi skor acak karena blur) -> keputusan TERIMA/TOLAK
  -> (opsional) dicatat otomatis ke riwayat -> menunggu kotak keluar frame -> barang berikutnya.
"""
import io
import threading
import time
from datetime import datetime
from pathlib import Path

import numpy as np
from PIL import Image

import db
from inference import IMG, _gradcam, crop_box, overlay

FOTO_DIR = Path(__file__).resolve().parent / "foto_inspeksi"

STABIL_N = 4         # jumlah frame stabil yang dipakai untuk satu keputusan
GERAK_MAKS = 8.0     # selisih rata-rata piksel antar frame; di atas ini dianggap masih bergerak
HILANG_N = 6         # frame tanpa kotak berturut-turut sebelum barang dianggap sudah lewat
MAKS_SISI = 1280     # frame diperkecil dulu supaya deteksi cepat


def _kecil(img224):
    g = np.asarray(Image.fromarray(img224).convert("L").resize((32, 32)), dtype=np.float32)
    return g


class LiveInspector:
    def __init__(self, model, kam):
        self.model = model
        self.kam = kam
        self.ambang = 50.0
        self.auto_log = True
        self.status = "Menunggu kamera..."
        self.hasil = None                       # hasil keputusan terakhir
        self.hitung = {"terima": 0, "tolak": 0}
        self.riwayat = []                       # 10 keputusan terakhir
        self.aktif = True
        threading.Thread(target=self._loop, daemon=True).start()

    def stop(self):
        self.aktif = False

    # ------------------------------------------------------------------ loop utama
    def _loop(self):
        terakhir = 0.0
        sedang = "menunggu"          # menunggu | melacak | selesai
        hilang = 0
        sebelumnya = None
        skor_list = []
        while self.aktif:
            k = self.kam
            if not k.segar():
                self.status = k.pesan or "Menunggu gambar dari HP..."
                time.sleep(0.3)
                continue
            if k.waktu == terakhir:
                time.sleep(0.03)
                continue
            terakhir, jpeg = k.waktu, k.frame
            try:
                img = Image.open(io.BytesIO(jpeg)).convert("RGB")
                img.thumbnail((MAKS_SISI, MAKS_SISI))
                img = np.asarray(img)
                crop, ok = crop_box(img)
            except Exception:
                continue

            if not ok:
                hilang += 1
                if hilang >= HILANG_N:
                    sebelumnya, skor_list = None, []
                    if sedang != "menunggu":
                        sedang = "menunggu"
                    self.status = "Menunggu barang..."
                continue
            hilang = 0
            if sedang == "selesai":
                self.status = "Keputusan dibuat - ambil barang, lalu masukkan barang berikutnya"
                continue

            img224 = np.asarray(Image.fromarray(crop).resize((IMG, IMG), Image.BILINEAR), dtype=np.uint8)
            kecil = _kecil(img224)
            if sebelumnya is not None and float(np.abs(kecil - sebelumnya).mean()) < GERAK_MAKS:
                pass
            else:
                skor_list = []
            sebelumnya = kecil

            sedang = "melacak"
            x = img224[None].astype("float32")
            skor_list.append(float(self.model(x, training=False).numpy()[0, 0]))
            self.status = f"Kotak terdeteksi - menahan posisi ({len(skor_list)}/{STABIL_N})"
            if len(skor_list) < STABIL_N:
                continue

            skor = float(np.median(skor_list)) * 100
            try:
                _, cam = _gradcam(self.model, img224)
                heat = overlay(img224, cam)
            except Exception:
                heat = img224
            self._putuskan(skor, img224, heat, jpeg)
            sedang, skor_list, sebelumnya = "selesai", [], None

    # ------------------------------------------------------------------ keputusan
    def _putuskan(self, skor, img224, heat, jpeg):
        rek = "tolak" if skor > self.ambang else "terima"
        self.hitung[rek] += 1
        waktu = datetime.now()
        if self.auto_log:
            try:
                FOTO_DIR.mkdir(exist_ok=True)
                nama = FOTO_DIR / f"{waktu:%Y%m%d_%H%M%S}_live_{rek}.jpg"
                nama.write_bytes(jpeg)
                db.simpan(round(skor, 2), self.ambang, rek, rek, str(nama.relative_to(nama.parent.parent)))
            except Exception:
                pass
        self.hasil = {"skor": skor, "rek": rek, "ambang": self.ambang, "crop": img224,
                      "heatmap": heat, "waktu": waktu}
        self.riwayat.insert(0, (f"{waktu:%H:%M:%S}", round(skor, 1), rek.upper()))
        del self.riwayat[10:]
        self.status = "Keputusan dibuat - ambil barang, lalu masukkan barang berikutnya"


_inspektor = {}


def ambil(model, kam):
    """Satu inspektor per kamera; dibuat ulang kalau kameranya berganti."""
    i = _inspektor.get("i")
    if i is None or not i.aktif or i.kam is not kam:
        if i is not None:
            i.stop()
        i = _inspektor["i"] = LiveInspector(model, kam)
    return i


def matikan():
    i = _inspektor.pop("i", None)
    if i is not None:
        i.stop()
