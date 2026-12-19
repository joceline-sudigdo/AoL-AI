"""[NAMA AI] - Halaman Inspeksi kotak Dental Kit.

Jalankan dari folder AoL:
    streamlit run app/app.py
"""
import hashlib
import io
from datetime import datetime
from pathlib import Path

import numpy as np
import streamlit as st
from PIL import Image, ImageOps

import db
import kamera
import live
from inference import analyze, load_model

FOTO_DIR = Path(__file__).resolve().parent / "foto_inspeksi"

st.set_page_config(page_title="[NAMA AI] - Inspeksi Kemasan", layout="wide")


@st.cache_resource(show_spinner="Memuat model...")
def get_model():
    return load_model()


# ---------------- Sidebar: pengaturan ----------------
st.sidebar.header("Pengaturan")
ambang = st.sidebar.slider(
    "Ambang batas skor kerusakan (%)", 0, 100, 50, 1,
    help="Kotak dengan skor di atas ambang direkomendasikan untuk DITOLAK.")
sumber = st.sidebar.radio("Sumber gambar", ["Kamera HP (IP)", "Mode live (conveyor)", "Kamera browser", "Upload foto"])
if sumber in ("Kamera HP (IP)", "Mode live (conveyor)"):
    alamat = st.sidebar.text_input(
        "Alamat kamera HP (IP:port)", value="192.168.1.5:4747", key="alamat",
        help="DroidCam: IP:4747. IP Webcam: IP:8080. Lihat alamatnya di aplikasi di HP. "
             "DroidCam Client di laptop jangan disambungkan (HP hanya melayani satu koneksi).")
st.sidebar.caption("Tips: kotak diletakkan di atas alas gelap polos, kamera tegak lurus dari atas, "
                   "tanpa tangan di dalam gambar.")

st.title("Inspeksi Kemasan Dental Kit")

# ---------------- Mode live (conveyor): analisis otomatis tanpa klik ----------------
if sumber == "Mode live (conveyor)":
    catat = st.sidebar.checkbox("Catat keputusan otomatis ke riwayat", value=True,
                                help="Setiap barang yang diputuskan langsung disimpan (foto + skor).")
    k = kamera.ambil(kamera.buat_url(alamat))
    li = live.ambil(get_model(), k)
    li.ambang, li.auto_log = ambang, catat

    @st.fragment(run_every=0.5)
    def panel_live():
        kiri, kanan = st.columns([1, 1])
        with kiri:
            if k.frame is not None:
                st.image(k.frame, caption="Kamera langsung", width=420)
            else:
                st.info(k.pesan or "Menunggu gambar dari HP...")
        with kanan:
            st.caption(f"Status: {li.status}")
            h = li.hasil
            if h is None:
                st.info("Masukkan barang ke depan kamera; analisis berjalan otomatis.")
            elif h["rek"] == "tolak":
                st.error(f"✖ TOLAK - skor {h['skor']:.1f}% > ambang {h['ambang']:.0f}%")
            else:
                st.success(f"✔ TERIMA - skor {h['skor']:.1f}% ≤ ambang {h['ambang']:.0f}%")
            c1, c2 = st.columns(2)
            c1.metric("Diterima", li.hitung["terima"])
            c2.metric("Ditolak", li.hitung["tolak"])
        if li.hasil is not None:
            a, b = st.columns(2)
            a.image(li.hasil["crop"], caption="Kotak yang dianalisis", width=240)
            b.image(li.hasil["heatmap"], caption="Heatmap Grad-CAM", width=240)
        if li.riwayat:
            st.dataframe([{"Jam": j, "Skor (%)": s, "Keputusan": r} for j, s, r in li.riwayat],
                         use_container_width=True, hide_index=True)

    panel_live()
    st.stop()

live.matikan()

# ---------------- Ambil gambar ----------------
@st.fragment(run_every=0.3)
def pratinjau(k):
    if k.pesan:
        st.warning(k.pesan)
    elif k.frame is None:
        st.info("Menunggu gambar dari HP...")
    else:
        st.image(k.frame, caption="Pratinjau langsung: atur posisi kotak, lalu klik Ambil foto", width=520)


data = None
if sumber == "Kamera HP (IP)":
    if st.toggle("Kamera aktif", value=True,
                 help="Matikan kalau HP mau dipakai aplikasi lain (HP hanya melayani satu koneksi)."):
        k = kamera.ambil(kamera.buat_url(alamat))
        pratinjau(k)
        if st.button("📷 Ambil foto", type="primary"):
            if k.segar():
                st.session_state["foto_ip"] = k.frame
            else:
                st.error(k.pesan or "Belum ada gambar dari HP. Tunggu pratinjau muncul, lalu coba lagi.")
    else:
        kamera.matikan()
    data = st.session_state.get("foto_ip")
else:
    kamera.matikan()
    if sumber == "Kamera browser":
        berkas = st.camera_input("Arahkan kamera ke kotak, lalu ambil foto")
    else:
        berkas = st.file_uploader("Pilih foto kotak", type=["jpg", "jpeg", "png"])
    data = berkas.getvalue() if berkas else None

if data is None:
    st.info("Belum ada gambar. Ambil foto atau upload foto kotak untuk mulai inspeksi.")
    st.stop()

kunci = hashlib.md5(data).hexdigest()  # identitas gambar, supaya keputusan tidak tersimpan dua kali
img = np.asarray(ImageOps.exif_transpose(Image.open(io.BytesIO(data))).convert("RGB"))

with st.spinner("Menganalisis..."):
    hasil = analyze(get_model(), img)

# ---------------- Kotak tidak terdeteksi ----------------
if not hasil["terdeteksi"]:
    st.warning("Kotak tidak terdeteksi. Pastikan seluruh kotak terlihat, berada di atas alas gelap, "
               "dan tidak tertutup tangan, lalu ambil foto ulang.")
    st.image(img, caption="Foto yang diterima", width=360)
    st.stop()

# ---------------- Hasil ----------------
skor = hasil["skor"]
rekomendasi = "tolak" if skor > ambang else "terima"

c1, c2, c3 = st.columns(3)
c1.image(img, caption="Foto asli")
c2.image(hasil["crop"], caption="Kotak yang dianalisis (dipotong otomatis)")
c3.image(hasil["heatmap"], caption="Heatmap Grad-CAM (merah = area paling mencurigakan)")

m1, m2 = st.columns([1, 2])
m1.metric("Skor kerusakan", f"{skor:.1f}%", delta=f"{skor - ambang:+.1f} dari ambang",
          delta_color="inverse")
with m2:
    st.progress(min(int(round(skor)), 100))
    if rekomendasi == "tolak":
        st.error(f"✖ Rekomendasi: TOLAK (skor {skor:.1f}% > ambang {ambang}%)")
    else:
        st.success(f"✔ Rekomendasi: TERIMA (skor {skor:.1f}% ≤ ambang {ambang}%)")

# ---------------- Keputusan pengguna ----------------
st.subheader("Keputusan")
sudah = st.session_state.get("tersimpan", {})
if kunci in sudah:
    st.info(f"Keputusan untuk foto ini sudah disimpan: **{sudah[kunci].upper()}**. "
            "Ambil foto berikutnya untuk inspeksi baru.")
else:
    b1, b2, _ = st.columns([1, 1, 3])
    keputusan = None
    if b1.button("✔ Terima", type="primary" if rekomendasi == "terima" else "secondary",
                 use_container_width=True):
        keputusan = "terima"
    if b2.button("✖ Tolak", type="primary" if rekomendasi == "tolak" else "secondary",
                 use_container_width=True):
        keputusan = "tolak"
    if keputusan:
        FOTO_DIR.mkdir(exist_ok=True)
        nama = FOTO_DIR / f"{datetime.now():%Y%m%d_%H%M%S}_{keputusan}.jpg"
        Image.fromarray(img).save(nama, quality=95)
        db.simpan(round(skor, 2), ambang, rekomendasi, keputusan, str(nama.relative_to(nama.parent.parent)))
        sudah[kunci] = keputusan
        st.session_state["tersimpan"] = sudah
        st.rerun()
