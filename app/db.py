"""Riwayat inspeksi di SQLite (app/riwayat.db, dibuat otomatis)."""
import sqlite3
from datetime import datetime
from pathlib import Path

DB_PATH = Path(__file__).resolve().parent / "riwayat.db"


def _conn():
    c = sqlite3.connect(DB_PATH)
    c.execute("""CREATE TABLE IF NOT EXISTS inspeksi (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        waktu TEXT NOT NULL,
        skor REAL,                -- skor kerusakan 0-100 (NULL jika kotak tidak terdeteksi)
        ambang REAL NOT NULL,     -- ambang yang dipakai saat itu
        rekomendasi TEXT,         -- 'terima' / 'tolak' dari sistem
        keputusan TEXT NOT NULL,  -- 'terima' / 'tolak' dari pengguna
        file_foto TEXT            -- lokasi foto mentah
    )""")
    return c


def simpan(skor, ambang, rekomendasi, keputusan, file_foto):
    with _conn() as c:
        c.execute("INSERT INTO inspeksi (waktu, skor, ambang, rekomendasi, keputusan, file_foto) "
                  "VALUES (?, ?, ?, ?, ?, ?)",
                  (datetime.now().isoformat(timespec="seconds"), skor, ambang,
                   rekomendasi, keputusan, file_foto))


def semua():
    with _conn() as c:
        return c.execute("SELECT id, waktu, skor, ambang, rekomendasi, keputusan, file_foto "
                         "FROM inspeksi ORDER BY id DESC").fetchall()
