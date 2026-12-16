"""Lapisan penyimpanan data CAMZY menggunakan SQLite (bawaan Python, tanpa instalasi tambahan)."""
import hashlib
import os
import sqlite3

# File database disimpan di folder yang sama dengan database.py.
NAMA_FILE_DB = os.path.join(os.path.dirname(os.path.abspath(__file__)), "camzy.db")


def hash_password(password):
    return hashlib.sha256(password.encode("utf-8")).hexdigest()


class Database:
    def __init__(self, nama_file=NAMA_FILE_DB):
        # isolation_level=None -> tiap perintah langsung tersimpan (autocommit)
        self.__koneksi = sqlite3.connect(nama_file, isolation_level=None)
        self.__koneksi.row_factory = sqlite3.Row  # baris bisa dibaca per nama kolom
        self.__koneksi.execute("PRAGMA foreign_keys = ON")
        self.__buat_tabel()
        self.__isi_data_awal()

    # ---------------- helper ----------------
    def __ambil(self, sql, params=(), satu=False):
        kursor = self.__koneksi.execute(sql, params)
        return kursor.fetchone() if satu else kursor.fetchall()

    def __jalankan(self, sql, params=(), banyak=False):
        if banyak:
            self.__koneksi.executemany(sql, params)
        else:
            self.__koneksi.execute(sql, params)

    # ---------------- persiapan ----------------
    def __buat_tabel(self):
        self.__jalankan("""
            CREATE TABLE IF NOT EXISTS pengguna (
                id_pengguna   TEXT PRIMARY KEY,
                username      TEXT UNIQUE NOT NULL,
                nama          TEXT NOT NULL,
                password_hash TEXT NOT NULL,
                hak_akses     TEXT NOT NULL
            )""")
        self.__jalankan("""
            CREATE TABLE IF NOT EXISTS alat (
                kode    TEXT PRIMARY KEY,
                nama    TEXT NOT NULL,
                jenis   TEXT NOT NULL,
                status  TEXT NOT NULL DEFAULT 'Tersedia',
                kondisi TEXT NOT NULL DEFAULT 'Baik'
            )""")
        self.__jalankan("""
            CREATE TABLE IF NOT EXISTS peminjaman (
                id_pinjam            TEXT PRIMARY KEY,
                id_peminjam          TEXT NOT NULL REFERENCES pengguna(id_pengguna),
                kode_alat            TEXT NOT NULL REFERENCES alat(kode),
                tanggal_pinjam       TEXT NOT NULL,
                tanggal_kembali      TEXT NOT NULL,
                tanggal_dikembalikan TEXT,
                status               TEXT NOT NULL,
                denda                INTEGER NOT NULL DEFAULT 0,
                alasan_penolakan     TEXT
            )""")
        # Migrasi: database lama belum punya kolom alasan_penolakan.
        kolom = [b["name"] for b in self.__ambil("PRAGMA table_info(peminjaman)")]
        if "alasan_penolakan" not in kolom:
            self.__jalankan("ALTER TABLE peminjaman ADD COLUMN alasan_penolakan TEXT")
        self.__jalankan("""
            CREATE TABLE IF NOT EXISTS pembayaran (
                id_bayar      TEXT PRIMARY KEY,
                id_pinjam     TEXT NOT NULL UNIQUE REFERENCES peminjaman(id_pinjam),
                metode        TEXT NOT NULL,
                jumlah        INTEGER NOT NULL,
                tanggal_bayar TEXT NOT NULL
            )""")

    def __isi_data_awal(self):
        if self.__ambil("SELECT COUNT(*) AS n FROM pengguna", satu=True)["n"] == 0:
            self.__jalankan(
                "INSERT INTO pengguna VALUES (?, ?, ?, ?, ?)",
                [("ADM001", "admin", "Admin CAMZY", hash_password("12345"), "Admin"),
                 ("PMJ001", "bintang", "Bintang", hash_password("12345"), "Peminjam")],
                banyak=True)
        if self.__ambil("SELECT COUNT(*) AS n FROM alat", satu=True)["n"] == 0:
            self.__jalankan(
                "INSERT INTO alat VALUES (?, ?, ?, ?, ?)",
                [("CAM001", "Kamera DSLR", "Kamera", "Tersedia", "Baik"),
                 ("CAM002", "Kamera Mirrorless", "Kamera", "Dipinjam", "Baik"),
                 ("LEN001", "Lensa 50mm", "Lensa", "Tersedia", "Baik"),
                 ("LEN002", "Lensa Tele", "Lensa", "Tersedia", "Baik"),
                 ("TRI001", "Tripod Aluminium", "Tripod", "Tersedia", "Baik"),
                 ("TRI002", "Tripod Profesional", "Tripod", "Tersedia", "Baik")],
                banyak=True)

    # ---------------- pengguna ----------------
    def verifikasi_login(self, username, password):
        baris = self.__ambil("SELECT * FROM pengguna WHERE username = ?", (username,), satu=True)
        if baris and baris["password_hash"] == hash_password(password):
            return baris
        return None

    def ambil_pengguna(self, id_pengguna):
        return self.__ambil("SELECT * FROM pengguna WHERE id_pengguna = ?", (id_pengguna,), satu=True)

    def ambil_pengguna_by_username(self, username):
        return self.__ambil("SELECT * FROM pengguna WHERE username = ?", (username,), satu=True)

    def tambah_pengguna(self, id_pengguna, username, nama, password, hak_akses):
        self.__jalankan("INSERT INTO pengguna VALUES (?, ?, ?, ?, ?)",
                        (id_pengguna, username, nama, hash_password(password), hak_akses))

    def nomor_pengguna_berikutnya(self, awalan):
        baris = self.__ambil(
            "SELECT MAX(CAST(SUBSTR(id_pengguna, 4) AS INTEGER)) AS n "
            "FROM pengguna WHERE id_pengguna LIKE ?", (awalan + "%",), satu=True)
        return (baris["n"] or 0) + 1

    # ---------------- alat ----------------
    def ambil_semua_alat(self):
        return self.__ambil("SELECT * FROM alat ORDER BY kode")

    def ambil_alat(self, kode):
        return self.__ambil("SELECT * FROM alat WHERE kode = ?", (kode,), satu=True)

    def ubah_alat(self, kode, status, kondisi):
        self.__jalankan("UPDATE alat SET status = ?, kondisi = ? WHERE kode = ?",
                        (status, kondisi, kode))

    # ---------------- peminjaman ----------------
    def ambil_semua_peminjaman(self):
        return self.__ambil("SELECT * FROM peminjaman ORDER BY id_pinjam")

    def tambah_peminjaman(self, id_pinjam, id_peminjam, kode_alat,
                          tanggal_pinjam, tanggal_kembali, status):
        self.__jalankan(
            "INSERT INTO peminjaman (id_pinjam, id_peminjam, kode_alat, "
            "tanggal_pinjam, tanggal_kembali, status) VALUES (?, ?, ?, ?, ?, ?)",
            (id_pinjam, id_peminjam, kode_alat, tanggal_pinjam, tanggal_kembali, status))

    def ubah_status_peminjaman(self, id_pinjam, status, alasan=None):
        self.__jalankan(
            "UPDATE peminjaman SET status = ?, alasan_penolakan = ? WHERE id_pinjam = ?",
            (status, alasan, id_pinjam))

    def catat_pengembalian(self, id_pinjam, tanggal_dikembalikan, denda, status):
        self.__jalankan(
            "UPDATE peminjaman SET tanggal_dikembalikan = ?, denda = ?, "
            "status = ? WHERE id_pinjam = ?",
            (tanggal_dikembalikan, denda, status, id_pinjam))

    def nomor_peminjaman_berikutnya(self):
        baris = self.__ambil(
            "SELECT MAX(CAST(SUBSTR(id_pinjam, 4) AS INTEGER)) AS n FROM peminjaman", satu=True)
        return (baris["n"] or 0) + 1

    # ---------------- pembayaran ----------------
    def ambil_pembayaran(self, id_pinjam):
        return self.__ambil("SELECT * FROM pembayaran WHERE id_pinjam = ?", (id_pinjam,), satu=True)

    def tambah_pembayaran(self, id_bayar, id_pinjam, metode, jumlah, tanggal_bayar):
        self.__jalankan("INSERT INTO pembayaran VALUES (?, ?, ?, ?, ?)",
                        (id_bayar, id_pinjam, metode, jumlah, tanggal_bayar))

    def nomor_pembayaran_berikutnya(self):
        baris = self.__ambil(
            "SELECT MAX(CAST(SUBSTR(id_bayar, 4) AS INTEGER)) AS n FROM pembayaran", satu=True)
        return (baris["n"] or 0) + 1

    def tutup(self):
        self.__koneksi.close()