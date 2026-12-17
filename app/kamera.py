"""Membaca stream MJPEG kamera HP (DroidCam / IP Webcam) di thread latar belakang.

HP hanya melayani satu koneksi, jadi satu koneksi dibuka terus selama kamera aktif.
Frame terbaru disimpan di `frame` (bytes JPEG); pratinjau dan tombol "Ambil foto"
sama-sama membaca dari situ.
"""
import threading
import time
import urllib.request

PESAN_SIBUK = ("HP terjangkau, tapi kamera sedang dipakai koneksi lain. Tutup DroidCam Client di laptop "
               "dan tab browser yang membuka alamat kamera, atau tutup-buka ulang aplikasi di HP.")


def buat_url(alamat):
    """'192.168.1.5:4747' -> 'http://192.168.1.5:4747/video'. Alamat yang sudah berisi path dipakai apa adanya."""
    alamat = alamat.strip().removeprefix("http://").rstrip("/")
    if "/" not in alamat:
        alamat += "/video"
    return "http://" + alamat


class KameraHP:
    def __init__(self, url):
        self.url = url
        self.frame = None       # JPEG terbaru
        self.waktu = 0.0        # kapan frame terbaru diterima
        self.pesan = "Menyambungkan ke HP..."
        self.aktif = True
        threading.Thread(target=self._loop, daemon=True).start()

    def stop(self):
        self.aktif = False

    def segar(self, detik=2.0):
        return self.frame is not None and time.time() - self.waktu < detik

    def _loop(self):
        while self.aktif:
            try:
                with urllib.request.urlopen(self.url, timeout=5) as r:
                    if "multipart" not in r.headers.get("Content-Type", ""):
                        self.pesan = PESAN_SIBUK
                    else:
                        self.pesan = None
                        self._baca(r)
            except OSError:
                self.pesan = (f"Tidak bisa terhubung ke {self.url}. Cek IP, pastikan HP dan laptop di WiFi "
                              "yang sama dan aplikasi kamera di HP terbuka.")
            if self.aktif:
                time.sleep(1.5)  # coba sambung lagi

    def _baca(self, r):
        buf = b""
        while self.aktif:
            potong = r.read(16384)
            if not potong:
                return
            buf += potong
            while True:
                a = buf.find(b"\xff\xd8")
                b = buf.find(b"\xff\xd9", a + 2) if a >= 0 else -1
                if b < 0:
                    break
                self.frame, self.waktu = buf[a:b + 2], time.time()
                buf = buf[b + 2:]
            if len(buf) > 4_000_000:  # jaga-jaga stream rusak
                buf = b""


_kamera = {}  # satu objek per URL, hidup selama server Streamlit jalan


def ambil(url):
    for u in list(_kamera):
        if u != url:
            _kamera.pop(u).stop()
    k = _kamera.get(url)
    if k is None or not k.aktif:
        k = _kamera[url] = KameraHP(url)
    return k


def matikan():
    for k in _kamera.values():
        k.stop()
    _kamera.clear()
