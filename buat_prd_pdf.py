"""Membuat PRD pembagian tugas (PDF). Jalankan: python buat_prd_pdf.py"""
from pathlib import Path

from reportlab.lib import colors
from reportlab.lib.enums import TA_JUSTIFY
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.units import mm
from reportlab.platypus import KeepTogether, PageBreak, Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle

OUT = Path(__file__).resolve().parent / "PRD_Pembagian_Tugas.pdf"
INK, MUTED, LINE = colors.HexColor("#191919"), colors.HexColor("#666666"), colors.HexColor("#d0d0d0")
BLUE, ORANGE, SOFT = colors.HexColor("#257de0"), colors.HexColor("#f47230"), colors.HexColor("#eef4fc")

body = ParagraphStyle("b", fontName="Helvetica", fontSize=8.7, leading=11.4, textColor=INK, alignment=TA_JUSTIFY)
cell = ParagraphStyle("c", parent=body, fontSize=8, leading=10, alignment=0)
cellb = ParagraphStyle("cb", parent=cell, fontName="Helvetica-Bold")
small = ParagraphStyle("s", parent=body, fontSize=7.6, leading=9.6, textColor=MUTED, alignment=0)
h1 = ParagraphStyle("h1", fontName="Helvetica-Bold", fontSize=17, leading=20, textColor=INK)
sub = ParagraphStyle("sub", parent=body, fontSize=9, textColor=MUTED, alignment=0)
h2 = ParagraphStyle("h2", fontName="Helvetica-Bold", fontSize=10.4, leading=13, textColor=BLUE, spaceBefore=8, spaceAfter=3)
h3 = ParagraphStyle("h3", fontName="Helvetica-Bold", fontSize=9.2, leading=12, textColor=INK, spaceBefore=4, spaceAfter=1.5)
bul = ParagraphStyle("bul", parent=body, leftIndent=10, bulletIndent=0, spaceAfter=1.3, alignment=0)

P = lambda t, s=body: Paragraph(t, s)
B = lambda t: Paragraph(t, bul, bulletText="-")
CK = lambda t: Paragraph(t, bul, bulletText="[ ]")


def tabel(rows, widths, head=True):
    data = [[P(c, cellb if (head and i == 0) else cell) for c in r] for i, r in enumerate(rows)]
    t = Table(data, colWidths=widths, repeatRows=1 if head else 0)
    st = [("VALIGN", (0, 0), (-1, -1), "TOP"), ("LINEBELOW", (0, 0), (-1, -1), 0.4, LINE),
          ("TOPPADDING", (0, 0), (-1, -1), 2.4), ("BOTTOMPADDING", (0, 0), (-1, -1), 2.4),
          ("LEFTPADDING", (0, 0), (-1, -1), 3), ("RIGHTPADDING", (0, 0), (-1, -1), 3)]
    if head:
        st += [("BACKGROUND", (0, 0), (-1, 0), SOFT), ("LINEBELOW", (0, 0), (-1, 0), 0.8, BLUE)]
    t.setStyle(TableStyle(st))
    return t


def footer(c, doc):
    c.saveState()
    c.setFont("Helvetica", 7)
    c.setFillColor(MUTED)
    c.drawString(15 * mm, 8 * mm, "PRD [NAMA AI] - Pembagian Tugas | COMP6853004 Artificial Intelligence")
    c.drawRightString(A4[0] - 15 * mm, 8 * mm, f"Halaman {doc.page}")
    c.restoreState()


doc = SimpleDocTemplate(str(OUT), pagesize=A4, leftMargin=15 * mm, rightMargin=15 * mm, topMargin=13 * mm,
                        bottomMargin=14 * mm, title="PRD [NAMA AI] - Pembagian Tugas", author="")
W = A4[0] - 30 * mm
s = []

# ------------------------------ Halaman 1 ------------------------------
s += [P("PRD: [NAMA AI] - Tahap Penyempurnaan", h1),
      P("Pembagian tugas tim (3 orang) setelah presentasi ke dosen. Proyek AoL, COMP6853004 Artificial Intelligence", sub)]

s += [P("1. Tujuan dan keadaan sekarang", h2),
      P("<b>Produk:</b> sistem inspeksi visual kotak Dental Kit putih. Kamera memotret kotak, model "
        "(EfficientNetB0) memberi skor kerusakan 0-100% dan heatmap Grad-CAM, lalu petugas memutuskan Terima atau Tolak. "
        "<b>Sekarang:</b> model dan aplikasi Streamlit lokal sudah jalan, tetapi foto asli baru 14 (U01 OK, U02 cacat), "
        "AUC leave-one-unit-out 0,98 dengan akurasi 0,50 (ambang belum cocok), dan aplikasi belum online. "
        "<b>Target tahap ini:</b> data asli lebih banyak dan seimbang, model dilatih ulang dan dievaluasi dengan benar, "
        "aplikasi dapat dibuka lewat link publik, dan seluruh berkas pengumpulan lengkap.")]

s += [P("2. Hasil akhir yang harus dikumpulkan", h2),
      tabel([["No", "Berkas", "Catatan"],
             ["1", "Proposal sampai BAB 5 (docx dan pdf)", "Struktur bab: lihat bagian 6 (perlu dikonfirmasi)"],
             ["2", "Gambar pipeline diagram (file mentah dan PNG)", "Memuat alur sistem dan arsitektur model"],
             ["3", "Notepad: tautan YouTube (presentasi dan demo produk) dan tautan produk", "Tautan produk = alamat aplikasi online"],
             ["4", "AOL Form dan AI Form yang sudah dicentang", "Diperiksa ulang sebelum upload"]],
            [8 * mm, W - 8 * mm - 62 * mm, 62 * mm])]

s += [P("3. Ringkasan pembagian tugas", h2),
      tabel([["Anggota", "Fokus", "Hasil utama"],
             ["<b>Nathan</b>", "Training model dan AI online (web)",
              "Model final dan evaluasinya; aplikasi online dengan tautan publik"],
             ["<b>[Nama kamu]</b>", "Dataset dan laporan yang berkaitan dengan data/implementasi",
              "Dataset foto asli baru, terlabel; Bab 4 (dataset dan algoritma); diagram pipeline"],
             ["<b>Annisa</b>", "Laporan akhir, video, dan berkas pengumpulan",
              "Laporan gabungan (docx, pdf); video presentasi dan demo; notepad; AOL Form dan AI Form"]],
            [30 * mm, 62 * mm, W - 92 * mm]),
      Spacer(1, 3),
      P("Bagian laporan dibagi supaya tidak tumpang tindih: [Nama kamu] menulis bagian yang bersumber dari data dan implementasi; "
        "Annisa menggabungkan semuanya, menulis bagian lain, dan memeriksa format akhir. Angka evaluasi datang "
        "dari Nathan, biaya dari [Nama kamu], keduanya ditulis oleh Annisa.", small)]

s += [P("4. Aturan bersama (agar data dan hasil jujur)", h2),
      B("<b>Satu kondisi foto untuk semuanya:</b> HP di stand tegak lurus dari atas, alas gelap polos, kotak diletakkan utuh, "
        "tanpa tangan atau benda lain di dalam gambar, aplikasi kamera sama dengan yang dipakai demo."),
      B("<b>Foto sebelum-sesudah:</b> satu kotak difoto dalam keadaan bagus (OK), lalu dirusak dan difoto lagi (cacat). "
        "Tujuannya agar model belajar kerusakannya, bukan menghafal kotak."),
      B("<b>Aturan label tertulis (2-3 kalimat):</b> kotak yang masih diterima pabrik diberi label OK, termasuk penyok sangat kecil. "
        "Aturan ini dipakai semua orang dan dikutip di laporan."),
      B("<b>Pembagian dataset per kotak, bukan per foto:</b> training ±70%, validasi ±15%, test ±15%. Foto dari kotak yang sama tidak "
        "boleh berada di dua bagian. Gambar Gemini hanya untuk training."),
      B("<b>Kotak khusus demo (±3):</b> tidak pernah dipakai untuk training atau tuning; menjadi bagian test dan bahan video demo."),
      B("<b>Penamaan file:</b> mengikuti format yang ada, misal <font face='Courier'>packaging_dentalkit-putih_U06_atas-meja_01.jpg</font>, "
        "ditaruh di <font face='Courier'>Dataset_berlabel/packaging/ok</font> atau <font face='Courier'>/cacat</font>. Foto asli di "
        "<font face='Courier'>Dataset/</font> tidak diubah.")]

# ------------------------------ Halaman 2 ------------------------------
s.append(PageBreak())
s += [P("5. Penjelasan tugas per orang", h2)]

s += [P("5.1  Nathan: Training model dan AI online", h3),
      P("<b>A. Training dan evaluasi</b>", body),
      CK("Bagi dataset 70/15/15 per kotak; catat daftar kotak tiap bagian (untuk laporan)."),
      CK("Jalankan ulang langkah 2-5 (siapkan gambar, evaluasi, train final, Grad-CAM) dengan data baru dari [Nama kamu]."),
      CK("<b>Tuning hyperparameter</b> dengan data validasi: learning rate, dropout, epoch, ukuran input (224/384), backbone beku atau "
         "fine-tuning. Hasilnya berupa tabel."),
      CK("Bandingkan dengan MobileNetV2 (dan ViT bila transformer diwajibkan dosen)."),
      CK("Hitung <b>akurasi, precision, recall, F1, ROC-AUC</b> dan confusion matrix pada data test."),
      CK("Pilih <b>ambang batas</b> dari data validasi (utamakan recall cacat) dan jelaskan alasannya."),
      CK("Serahkan ke Annisa dan [Nama kamu]: tabel tuning, tabel metrik, confusion matrix, Grad-CAM, penjelasan ambang."),
      P("<b>B. AI online (web)</b>", body),
      CK("Siapkan berkas deploy: daftar library, pengaturan, dan model yang cukup ringan (konversi ke TFLite/ONNX bila memori tidak cukup)."),
      CK("Pilih tempat hosting (Hugging Face Spaces atau Streamlit Community Cloud) dan deploy. Menaruh kode di internet memerlukan "
         "persetujuan tim lebih dulu."),
      CK("Mode kamera HP lewat browser (ambil foto) dan mode upload; kamera IP hanya untuk lokal."),
      CK("Uji dari HP asli: waktu respons, tampilan, kotak tidak terdeteksi, simpan keputusan."),
      CK("Serahkan ke Annisa: tautan produk yang stabil, dan panduan singkat cara pakai untuk video demo."),
      P("<b>Selesai bila:</b> tautan online bisa dibuka dari HP dan laptop lain, menghasilkan skor, heatmap dan rekomendasi; "
        "tabel tuning dan metrik lengkap. <b>Opsional:</b> live detection (video langsung) setelah semuanya selesai.", small)]

s += [P("Langkah training (step by step, untuk Nathan)", h3),
      P("Jalankan dari folder <font face='Courier'>AoL</font> di terminal sendiri, satu langkah per waktu, dan lihat hasilnya "
        "sebelum lanjut. Prasyarat: Python 3.12 dengan TensorFlow, scikit-learn, opencv, matplotlib.", small),
      tabel([["Langkah", "Perintah", "Yang dicek / hasil"],
             ["0. Siapkan data", "Terima foto baru dari [Nama kamu]; pastikan sudah ada di <font face='Courier'>Dataset_berlabel/packaging/</font> "
                                  "dan terdaftar di <font face='Courier'>labels.csv</font>",
              "Satu kotak tidak boleh ada di dua bagian data"],
             ["1. Cek data", "<font face='Courier'>python training/langkah1_cek_data.py</font>",
              "Jumlah per kelas, sumber, unit; tidak ada file hilang"],
             ["2. Siapkan gambar", "<font face='Courier'>python training/langkah2_siapkan_gambar.py</font>",
              "Potong otomatis; lihat <font face='Courier'>contoh_potong.png</font> dan <font face='Courier'>gagal_potong.txt</font>. "
              "Kalau banyak gagal, kembalikan ke [Nama kamu] untuk foto ulang"],
             ["3. Bagi dataset", "Tentukan daftar kotak untuk training (±70%), validasi (±15%), test (±15%). "
                                 "<i>Skrip pembagian ini belum ada, dibuat saat langkah ini dikerjakan</i>",
              "Catat daftar kotak tiap bagian (untuk laporan). Kotak demo masuk test"],
             ["4. Baseline", "<font face='Courier'>python training/langkah3_evaluasi.py --model efficientnetb0</font> "
                             "(boleh <font face='Courier'>--fold U06</font> dulu untuk satu kotak)",
              "Akurasi dan ROC-AUC; ini nilai awal untuk dibandingkan dengan hasil tuning"],
             ["5. Tuning", "Ulangi langkah 4 dengan satu pengaturan berubah tiap kali "
                           "(<font face='Courier'>--epochs</font>, learning rate, dropout, ukuran input). "
                           "<i>Pilihan learning rate dan dropout perlu ditambahkan ke skrip</i>",
              "Isi tabel tuning; nilai dari <b>data validasi</b>, bukan test"],
             ["6. Model pembanding", "<font face='Courier'>python training/langkah3_evaluasi.py --model mobilenetv2</font>",
              "Bandingkan dengan EfficientNetB0 (ViT bila diwajibkan dosen)"],
             ["7. Pilih ambang", "Dari data validasi, cari ambang yang memberi recall cacat tinggi dengan F1 baik "
                                 "(<font face='Courier'>--threshold</font>)",
              "Tulis alasan memilih ambang itu"],
             ["8. Latih model final", "<font face='Courier'>python training/langkah4_train_final.py --model efficientnetb0</font>",
              "Model tersimpan di <font face='Courier'>training/models/</font> dan kurva training"],
             ["9. Uji di data test", "Evaluasi model final pada kotak test (sekali saja)",
              "Akurasi, precision, recall, F1, ROC-AUC, confusion matrix"],
             ["10. Grad-CAM", "<font face='Courier'>python training/langkah5_gradcam.py --model efficientnetb0</font>",
              "Heatmap menyala di kerusakan, bukan di jari atau latar"],
             ["11. Gambar laporan", "<font face='Courier'>python training/buat_gambar_laporan.py</font> (perbarui isinya dengan hasil baru)",
              "Gambar dan tabel untuk Annisa"],
             ["12. Pasang di web", "Ganti model yang dipakai aplikasi online dengan model final",
              "Uji ulang aplikasi dari HP"]],
            [26 * mm, W - 26 * mm - 58 * mm, 58 * mm]),
      Spacer(1, 2),
      P("Aturan: data test hanya dipakai di langkah 9. Kalau hasil test dipakai untuk memilih pengaturan, angkanya tidak jujur lagi.", small)]

s += [P("5.2  [Nama kamu]: Dataset dan laporan terkait", h3),
      P("<b>A. Dataset</b>", body),
      CK("Kumpulkan 10-15 kotak putih baru (U06 dst.). Tiap kotak: sekitar 5 foto OK, lalu rusak dan foto sekitar 5 foto per tahap "
         "kerusakan (penyok sudut, sisi tertekan, sobek, lipatan, noda, baret). Variasi boleh: geser, putar 180 derajat, cahaya beda."),
      CK("Target total: sekitar 60-75 foto OK dan 60-100 foto cacat. Seimbang di tiap kotak bila bisa."),
      CK("Pasang label benar dan beri nama file sesuai format; tulis tabel pencatatan (kotak, kondisi, jumlah foto, tanggal). "
         "Tambahkan juga baris foto baru ke <font face='Courier'>labels.csv</font> (kolom unit, sudut, kelas, jenis_cacat), "
         "karena skrip training hanya membaca foto yang terdaftar di sana."),
      CK("Sisihkan 3 kotak khusus demo (1 dibiarkan bagus, 2 dirusak) dan tandai jelas."),
      P("<b>B. Laporan dan diagram</b>", body),
      CK("Bab 4 bagian <b>Dataset</b>: sumber, isi, jumlah per kelas, aturan label, pembagian training/validasi/test."),
      CK("Bab 4 bagian <b>Algoritma dan implementasi</b>: potong otomatis, EfficientNetB0, Grad-CAM, cara kerja aplikasi."),
      CK("<b>Diagram pipeline</b> (file mentah dan PNG): kamera, potong otomatis, model, skor, rekomendasi, riwayat."),
      CK("Biaya: daftar alat dan layanan yang dipakai, dan biaya masing-masing (Bab Biaya)."),
      P("<b>Selesai bila:</b> folder dataset baru terisi, tabel pencatatan lengkap, dan bagian laporan di atas sudah ditulis dan diserahkan ke Annisa.", small)]

s += [P("5.3  Annisa: Laporan akhir, video, dan berkas pengumpulan", h3),
      CK("Gabungkan seluruh bab menjadi satu proposal (<b>docx dan pdf</b>), rapikan format, penomoran, tabel dan gambar."),
      CK("Tulis bagian <b>Evaluasi</b> dari angka dan gambar Nathan, serta <b>Kesimpulan</b>."),
      CK("Rekam <b>video presentasi</b> dan <b>video demo produk</b> (pakai kotak khusus demo dan tautan online); unggah ke YouTube."),
      CK("Buat berkas notepad: tautan YouTube (presentasi dan demo) dan tautan produk."),
      CK("Isi dan periksa <b>AOL Form dan AI Form</b> (pastikan jawaban sesuai isi laporan, termasuk penggunaan AI)."),
      CK("Pemeriksaan akhir: semua berkas sesuai daftar di bagian 2, lalu upload."),
      P("<b>Selesai bila:</b> keempat berkas pengumpulan lengkap dan tautan di notepad sudah dicoba dibuka.", small)]

# ------------------------------ Halaman 3 ------------------------------
s += [P("6. Struktur laporan (menunggu konfirmasi)", h2),
      P("Ada dua versi yang bertentangan: (a) ketentuan upload: <i>Bab 4 = implementasi dan produk, Bab 5 = kesimpulan</i>; "
        "(b) permintaan awal: <i>Bab 4 implementasi, Bab 5 evaluasi, Bab 6 biaya</i>. Usulan agar sesuai ketentuan upload "
        "(sampai Bab 5): <b>Bab 4 Implementasi dan Produk</b> (dataset, algoritma, pipeline, prosedur, tuning); "
        "<b>Bab 5 Evaluasi, Biaya, dan Kesimpulan</b>. Pembagian tugas di atas tetap berlaku untuk kedua versi.")]

s += [P("7. Urutan kerja dan ketergantungan", h2),
      tabel([["Fase", "Nathan", "[Nama kamu]", "Annisa"],
             ["1. Persiapan", "Setup deploy dengan model sementara; rancang pembagian dataset",
              "Tulis aturan label; mulai ambil foto", "Konfirmasi struktur bab; siapkan kerangka laporan"],
             ["2. Data dan web", "Deploy versi awal dan uji di HP", "Selesaikan 10-15 kotak, tandai kotak demo",
              "Isi bagian laporan yang sudah pasti (pendahuluan, prosedur)"],
             ["3. Training", "Latih ulang, tuning, banding model, pilih ambang", "Tulis Bab 4 dataset, diagram, biaya",
              "Terima tulisan Nathan, rapikan"],
             ["4. Evaluasi dan media", "Serahkan angka final; update model di web", "Cek ulang isi Bab 4 dengan angka final",
              "Tulis Evaluasi dan Kesimpulan; rekam video demo dan presentasi"],
             ["5. Pengumpulan", "Pastikan tautan produk aktif", "Periksa dataset dan diagram",
              "Notepad, AOL dan AI Form, upload"]],
            [27 * mm, (W - 27 * mm) / 3, (W - 27 * mm) / 3, (W - 27 * mm) / 3]),
      Spacer(1, 3),
      P("<b>Ketergantungan utama:</b> data [Nama kamu], lalu training Nathan, lalu angka evaluasi dan model web, lalu laporan dan video "
        "Annisa. Fase 1-2 bisa jalan bersamaan sehingga tidak ada yang menunggu.", small)]

s += [P("8. Risiko dan penanganan", h2),
      tabel([["Risiko", "Penanganan"],
             ["Foto asli terlalu sedikit atau tidak seimbang, model tetap menghafal", "Target jumlah di 5.2; foto sebelum-sesudah dari kotak yang sama"],
             ["Hasil demo kelihatan bagus hanya karena model pernah melihat kotaknya", "Kotak khusus demo tidak boleh dipakai training atau tuning"],
             ["Server gratis kehabisan memori karena TensorFlow", "Konversi model ke TFLite/ONNX; atau pilih Hugging Face Spaces"],
             ["Skor kotak OK masih tinggi pada foto asli", "Pilih ambang dari data validasi; training ulang dengan data baru"],
             ["Kamera IP tidak bisa dipakai online", "Online memakai kamera browser HP; kamera IP hanya untuk lokal"],
             ["Transformer ternyata diwajibkan dosen", "Tambah ViT sebagai model pembanding di tuning dan diagram"],
             ["Aturan penggunaan AI di tugas", "Annisa mencocokkan isi AI Form dengan kenyataan (data sintetis Gemini, bantuan Claude)"]],
            [W * 0.5, W * 0.5])]

doc.build(s, onFirstPage=footer, onLaterPages=footer)
print("ok", OUT)
