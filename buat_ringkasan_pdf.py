"""Membuat ringkasan proyek (PDF, 2 halaman). Jalankan: python buat_ringkasan_pdf.py"""
from pathlib import Path

from reportlab.graphics.shapes import Drawing, Line, Polygon, Rect, String
from reportlab.lib import colors
from reportlab.lib.enums import TA_JUSTIFY
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.units import mm
from reportlab.platypus import (Image, KeepTogether, Paragraph, SimpleDocTemplate,
                                Spacer, Table, TableStyle)

ROOT = Path(__file__).resolve().parent
GAMBAR = ROOT / "training" / "laporan_gambar"
OUT = ROOT / "Ringkasan_Proyek_AI.pdf"

INK, MUTED, LINE = colors.HexColor("#191919"), colors.HexColor("#666666"), colors.HexColor("#d0d0d0")
BLUE, ORANGE, SOFT = colors.HexColor("#257de0"), colors.HexColor("#f47230"), colors.HexColor("#eef4fc")

body = ParagraphStyle("b", fontName="Helvetica", fontSize=8.6, leading=11.2, textColor=INK, alignment=TA_JUSTIFY)
small = ParagraphStyle("s", parent=body, fontSize=7.6, leading=9.6, textColor=MUTED, alignment=0)
cell = ParagraphStyle("c", parent=body, fontSize=7.9, leading=9.8, alignment=0)
cellb = ParagraphStyle("cb", parent=cell, fontName="Helvetica-Bold")
h1 = ParagraphStyle("h1", fontName="Helvetica-Bold", fontSize=17, leading=20, textColor=INK)
sub = ParagraphStyle("sub", parent=body, fontSize=9, textColor=MUTED, alignment=0)
h2 = ParagraphStyle("h2", fontName="Helvetica-Bold", fontSize=10.2, leading=13, textColor=BLUE,
                    spaceBefore=7, spaceAfter=3)
bul = ParagraphStyle("bul", parent=body, leftIndent=9, bulletIndent=0, spaceAfter=1.2)

P = lambda t, s=body: Paragraph(t, s)
B = lambda t: Paragraph(t, bul, bulletText="-")


def tabel(rows, widths, head=True, zebra=True):
    data = [[P(c, cellb if (head and i == 0) else cell) for c in r] for i, r in enumerate(rows)]
    t = Table(data, colWidths=widths, repeatRows=1 if head else 0)
    st = [("VALIGN", (0, 0), (-1, -1), "TOP"), ("LINEBELOW", (0, 0), (-1, -1), 0.4, LINE),
          ("TOPPADDING", (0, 0), (-1, -1), 2.2), ("BOTTOMPADDING", (0, 0), (-1, -1), 2.2),
          ("LEFTPADDING", (0, 0), (-1, -1), 3), ("RIGHTPADDING", (0, 0), (-1, -1), 3)]
    if head:
        st += [("BACKGROUND", (0, 0), (-1, 0), SOFT), ("LINEBELOW", (0, 0), (-1, 0), 0.8, BLUE)]
    t.setStyle(TableStyle(st))
    return t


def diagram(w):
    """Alur sistem: 6 kotak berurutan + panah, dua baris keterangan di bawahnya."""
    h = 74
    d = Drawing(w, h)
    langkah = [("Kamera HP", "stand, tegak lurus"), ("Potong otomatis", "OpenCV, 224x224"),
               ("EfficientNetB0", "backbone beku"), ("Skor 0-100%", "sigmoid"),
               ("Rekomendasi", "skor vs ambang"), ("Keputusan", "Terima / Tolak")]
    n, gap = len(langkah), 9
    bw = (w - gap * (n - 1)) / n
    for i, (a, b) in enumerate(langkah):
        x = i * (bw + gap)
        warna = BLUE if i in (2, 3) else colors.white
        teks = colors.white if i in (2, 3) else INK
        d.add(Rect(x, 34, bw, 34, rx=4, ry=4, fillColor=warna, strokeColor=BLUE, strokeWidth=0.9))
        d.add(String(x + bw / 2, 54, a, fontName="Helvetica-Bold", fontSize=7.4, fillColor=teks, textAnchor="middle"))
        d.add(String(x + bw / 2, 42, b, fontName="Helvetica", fontSize=6.4, fillColor=teks, textAnchor="middle"))
        if i < n - 1:
            ax = x + bw
            d.add(Line(ax + 1, 51, ax + gap - 2, 51, strokeColor=MUTED, strokeWidth=0.9))
            d.add(Polygon([ax + gap - 2, 51, ax + gap - 5.5, 53.2, ax + gap - 5.5, 48.8], fillColor=MUTED,
                          strokeColor=MUTED, strokeWidth=0.3))
    # cabang Grad-CAM di bawah kotak model
    cx = 2 * (bw + gap) + bw / 2
    d.add(Line(cx, 34, cx, 21, strokeColor=ORANGE, strokeWidth=0.9))
    d.add(Rect(cx - 62, 5, 124, 16, rx=3, ry=3, fillColor=colors.white, strokeColor=ORANGE, strokeWidth=0.9))
    d.add(String(cx, 10.5, "Grad-CAM: heatmap area mencurigakan", fontName="Helvetica", fontSize=6.5,
                 fillColor=INK, textAnchor="middle"))
    # cabang riwayat
    rx = 5 * (bw + gap) + bw / 2
    d.add(Line(rx, 34, rx, 21, strokeColor=MUTED, strokeWidth=0.9))
    d.add(Rect(rx - 46, 5, 92, 16, rx=3, ry=3, fillColor=colors.white, strokeColor=MUTED, strokeWidth=0.9))
    d.add(String(rx, 10.5, "SQLite + foto tersimpan", fontName="Helvetica", fontSize=6.5, fillColor=INK,
                 textAnchor="middle"))
    return d


def footer(c, doc):
    c.saveState()
    c.setFont("Helvetica", 7)
    c.setFillColor(MUTED)
    c.drawString(15 * mm, 8 * mm, "[NAMA AI] - Ringkasan Proyek | COMP6853004 Artificial Intelligence")
    c.drawRightString(A4[0] - 15 * mm, 8 * mm, f"Halaman {doc.page}")
    c.restoreState()


doc = SimpleDocTemplate(str(OUT), pagesize=A4, leftMargin=15 * mm, rightMargin=15 * mm, topMargin=13 * mm,
                        bottomMargin=14 * mm, title="[NAMA AI] - Ringkasan Proyek", author="")
W = A4[0] - 30 * mm
s = []

# ------------------------------ Halaman 1 ------------------------------
s += [P("[NAMA AI]: Inspeksi Visual Kemasan Dental Kit", h1),
      P("Ringkasan proyek AoL, COMP6853004 Artificial Intelligence", sub), Spacer(1, 4)]

s += [P("1. Masalah dan solusi", h2),
      P("Kotak kertas putih <b>Dental Kit</b> (amenities hotel) selama ini dicek mata oleh petugas: lambat dan tidak "
        "konsisten. Sistem ini memotret kotak dengan kamera HP di atas stand, lalu model klasifikasi biner "
        "(<b>OK</b> atau <b>CACAT</b>) memberi <b>skor kerusakan 0-100%</b> dan heatmap area yang dicurigai. "
        "Skor dibandingkan dengan <b>ambang batas yang diatur pengguna</b> menjadi rekomendasi Terima atau Tolak; "
        "keputusan akhir tetap di tangan petugas dan dicatat ke riwayat.")]

s += [P("2. Alur sistem", h2), diagram(W)]

s += [P("3. Dataset", h2),
      tabel([["Sumber", "Isi", "Dipakai untuk"],
             ["Foto asli (HP)", "Kotak Dental Kit unit U01-U05, 3 varian (putih, kraft, hijau). Tiap unit hanya satu kelas "
                                "(OK <i>atau</i> cacat).", "Training dan evaluasi (LOUO)"],
             ["Gambar sintetis (Gemini)", "46 OK dan 69 cacat (sobek, penyok, kusut, noda) dengan prompt terkontrol, "
                                          "diberi label manual.", "Training saja"],
             ["Ruang lingkup saat ini", "Hanya <b>varian putih</b>. Setelah dipotong otomatis: <b>129 gambar</b> "
                                        "(sintetis 46 OK + 69 cacat, asli 7 OK + 7 cacat). 25 gambar gagal dipotong dan dibuang.",
              "-"]],
            [32 * mm, W - 32 * mm - 36 * mm, 36 * mm])]

s += [P("4. Algoritma", h2),
      tabel([["Tahap", "Metode", "Alasan"],
             ["Potong otomatis", "Otsu + Canny + jarak warna Lab, minAreaRect, validasi bentuk, perspective warp, "
                                 "resize 224x224", "Buang latar, samakan posisi; tanpa ini model mengandalkan latar"],
             ["Klasifikasi", "<b>EfficientNetB0</b> (transfer learning ImageNet, backbone beku) + GAP + Dropout 0,3 + "
                             "Dense sigmoid", "Ringan di CPU, akurat untuk data kecil, cocok dengan Grad-CAM"],
             ["Pelatihan", "Adam lr 1e-3, 15 epoch, batch 16, class weight; augmentasi flip, rotasi kecil, zoom, "
                           "brightness, contrast", "Data sedikit dan kelas tidak seimbang"],
             ["Penjelasan", "<b>Grad-CAM</b> pada fitur 7x7x1280", "Petugas bisa melihat <i>di mana</i> kerusakannya"],
             ["Evaluasi", "<b>Leave-one-unit-out</b> pada foto asli; akurasi (ambang 0,5) dan ROC-AUC",
              "Menguji ke kotak yang belum pernah dilihat"],
             ["Pembanding", "MobileNetV2 (rencana)", "Perbandingan akurasi dan kecepatan"]],
            [24 * mm, W - 24 * mm - 55 * mm, 55 * mm])]

s.append(Spacer(1, 1))
# ------------------------------ Halaman 2 ------------------------------
from reportlab.platypus import PageBreak
s.append(PageBreak())

s += [P("5. Hasil uji coba awal dan optimasi", h2),
      tabel([["Percobaan", "Perubahan", "Akurasi", "ROC-AUC", "Temuan"],
             ["P1", "3 varian, tanpa potong", "0,47", "0,41", "Model menghafal varian (kraft OK dinilai 77-94% cacat)"],
             ["P2", "Putih saja, tanpa potong", "0,29", "0,37", "Menghafal gaya foto; cacat kecil hilang di 224 px"],
             ["P3", "Putih + potong otomatis", "0,50", "<b>0,98</b>", "Urutan skor benar (AUC tinggi), tetapi semua foto asli "
                                                                      "di atas 50%: ambang perlu dikalibrasi"]],
            [19 * mm, 38 * mm, 15 * mm, 16 * mm, W - 88 * mm]),
      Spacer(1, 3),
      P("Optimasi terbesar bukan di arsitektur, tetapi di <b>data</b>: membatasi varian dan memotong kotak menaikkan AUC "
        "dari 0,41 ke 0,98. AUC tinggi dengan akurasi 0,50 berarti model sudah <i>mengurutkan</i> kotak dengan benar tetapi "
        "ambang 0,5 belum cocok; ambang akan dipilih dari data foto asli baru, bukan ditebak.", body), Spacer(1, 4)]

gw2, gw3 = (W - 6 * mm) * 0.42, (W - 6 * mm) * 0.58
im2 = Image(str(GAMBAR / "gambar2_skor.png"), width=gw2, height=gw2 * 720 / 1400)
im3 = Image(str(GAMBAR / "gambar3_gradcam.png"), width=gw3, height=gw3 * 780 / 1600)
fig = Table([[im2, im3], [P("Sebaran skor foto asli pada tiga percobaan", small),
                          P("Grad-CAM: pada kotak cacat heatmap jatuh di sobekan/penyok; false alarm pada kotak OK "
                            "berasal dari jari, pantulan cahaya, dan tulisan.", small)]],
            colWidths=[gw2 + 3 * mm, gw3 + 3 * mm])
fig.setStyle(TableStyle([("VALIGN", (0, 0), (-1, -1), "TOP"), ("LEFTPADDING", (0, 0), (-1, -1), 0),
                         ("RIGHTPADDING", (0, 0), (-1, -1), 3), ("TOPPADDING", (0, 0), (-1, -1), 1),
                         ("BOTTOMPADDING", (0, 0), (-1, -1), 1)]))
s.append(fig)

s += [P("6. Cara menggunakan aplikasi", h2),
      B("<b>Siapkan alat:</b> HP di stand, tegak lurus dari atas; kotak di atas alas gelap polos; tanpa tangan di "
        "dalam gambar. Aplikasi kamera IP (mis. IP Webcam) menyala dan laptop satu WiFi dengan HP."),
      B("<b>Jalankan:</b> <font face='Courier'>streamlit run app/app.py</font>, buka <font face='Courier'>localhost:8501</font>."),
      B("<b>Pilih sumber:</b> Kamera HP (isi IP:port), Kamera browser, atau Upload foto."),
      B("<b>Atur ambang</b> di sidebar, lihat pratinjau langsung, atur posisi kotak, klik <b>Ambil foto</b>."),
      B("<b>Baca hasil:</b> foto asli, kotak terpotong, heatmap, skor kerusakan, dan rekomendasi."),
      B("<b>Putuskan:</b> klik Terima atau Tolak. Foto dan keputusan tersimpan (SQLite) dan dapat dipakai sebagai data "
        "training berikutnya.")]

s += [P("7. Keterbatasan dan langkah berikutnya", h2),
      B("Foto asli baru 14 (U01 OK, U02 cacat); hasil belum final. Rencana: <b>foto sebelum-sesudah</b> dari kotak yang "
        "sama (OK lalu dirusak) untuk 10-15 kotak baru, di kondisi yang sama dengan demo."),
      B("Sisihkan beberapa kotak <b>khusus demo</b> yang tidak dipakai training, agar hasil demo jujur."),
      B("Pilih ambang dari data (maksimalkan recall cacat / F1), tambah precision, recall, dan F1."),
      B("Tuning hyperparameter (learning rate, dropout, epoch, ukuran input, fine-tuning) dan bandingkan dengan "
        "MobileNetV2 (serta ViT bila transformer diperlukan)."),
      B("Skor adalah <b>keyakinan model</b> bahwa kotak cacat, bukan persentase luas kerusakan.")]

doc.build(s, onFirstPage=footer, onLaterPages=footer)
print("ok", OUT)
