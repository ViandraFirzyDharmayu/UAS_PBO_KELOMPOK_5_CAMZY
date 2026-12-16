"""Logika aplikasi CAMZY: autentikasi, katalog, transaksi, dan pembayaran."""
from datetime import date
from database import Database
from models import (Admin, Peminjam, Alat, Kamera, Lensa, Tripod, Peminjaman,
                    Tunai, Transfer, EWallet)


class CamzyService:
    # Pemetaan teks di database -> class model (dipakai saat membangun objek).
    KELAS_ALAT = {"Kamera": Kamera, "Lensa": Lensa, "Tripod": Tripod}
    KELAS_PENGGUNA = {"Admin": Admin, "Peminjam": Peminjam}
    KELAS_METODE = {"Tunai": Tunai, "Transfer Bank": Transfer, "E-Wallet": EWallet}

    def __init__(self, db=None):
        self.__db = db or Database()

    # ------------------------------------------------------------------
    # Membangun objek model dari baris database
    # ------------------------------------------------------------------
    def __buat_pengguna(self, baris):
        kelas = self.KELAS_PENGGUNA[baris["hak_akses"]]
        return kelas(baris["id_pengguna"], baris["nama"], baris["password_hash"])

    def __buat_alat(self, baris):
        kelas = self.KELAS_ALAT[baris["jenis"]]
        return kelas(baris["kode"], baris["nama"], baris["status"], baris["kondisi"])

    def __buat_peminjaman(self, baris):
        peminjam = self.__buat_pengguna(self.__db.ambil_pengguna(baris["id_peminjam"]))
        alat = self.__buat_alat(self.__db.ambil_alat(baris["kode_alat"]))
        transaksi = Peminjaman(baris["id_pinjam"], peminjam, alat,
                               date.fromisoformat(baris["tanggal_pinjam"]),
                               date.fromisoformat(baris["tanggal_kembali"]))
        transaksi.set_status(baris["status"])
        transaksi.set_alasan_penolakan(baris["alasan_penolakan"])
        if baris["tanggal_dikembalikan"]:
            transaksi.set_data_pengembalian(
                date.fromisoformat(baris["tanggal_dikembalikan"]), baris["denda"])
        return transaksi

    def __simpan_alat(self, alat):
        self.__db.ubah_alat(alat.get_kode(), alat.get_status(), alat.get_kondisi())

    def __bentuk_pembayaran(self, kode, transaksi, metode, tanggal):
        if metode not in self.KELAS_METODE:
            raise ValueError("Metode pembayaran tidak valid.")
        return self.KELAS_METODE[metode](
            kode, transaksi.get_id(), transaksi.hitung_total_bayar(), tanggal)

    # ------------------------------------------------------------------
    # Fitur aplikasi
    # ------------------------------------------------------------------
    def login(self, username, password):
        baris = self.__db.verifikasi_login(username.strip().lower(), password)
        return self.__buat_pengguna(baris) if baris else None

    def daftar(self, nama, username, password, konfirmasi):
        """Mendaftarkan akun baru. Role SELALU Peminjam (admin tidak bisa dibuat dari sini)."""
        nama = nama.strip()
        username = username.strip().lower()
        if not nama or not username or not password:
            raise ValueError("Semua kolom wajib diisi.")
        if not (3 <= len(username) <= 30) or not username.replace("_", "").isalnum():
            raise ValueError("Username 3-30 karakter, hanya huruf, angka, dan underscore (_).")
        if len(password) < 5:
            raise ValueError("Password minimal 5 karakter.")
        if password != konfirmasi:
            raise ValueError("Konfirmasi password tidak cocok.")
        if self.__db.ambil_pengguna_by_username(username):
            raise ValueError("Username sudah dipakai, pilih yang lain.")
        id_baru = f"PMJ{self.__db.nomor_pengguna_berikutnya('PMJ'):03d}"
        self.__db.tambah_pengguna(id_baru, username, nama, password, "Peminjam")
        return self.__buat_pengguna(self.__db.ambil_pengguna(id_baru))

    def get_daftar_alat(self):
        return [self.__buat_alat(b) for b in self.__db.ambil_semua_alat()]

    def get_daftar_peminjaman(self, pengguna=None):
        semua = [self.__buat_peminjaman(b) for b in self.__db.ambil_semua_peminjaman()]
        if pengguna and pengguna.get_hak_akses() == "Peminjam":
            return [p for p in semua
                    if p.get_peminjam().get_id_pengguna() == pengguna.get_id_pengguna()]
        return semua

    def ajukan_peminjaman(self, pengguna, alat, tanggal_pinjam, tanggal_kembali):
        if pengguna.get_hak_akses() != "Peminjam":
            raise ValueError("Hanya peminjam yang dapat mengajukan peminjaman.")
        if alat.get_status() == "Perbaikan":
            raise ValueError("Alat sedang dalam perbaikan.")
        if alat.get_status() != "Tersedia":
            raise ValueError("Alat sedang dipinjam.")
        if tanggal_kembali <= tanggal_pinjam:
            raise ValueError("Tanggal kembali harus setelah tanggal pinjam.")
        if tanggal_pinjam < date.today():
            raise ValueError("Tanggal pinjam tidak boleh sebelum hari ini.")
        kode = f"PJM{self.__db.nomor_peminjaman_berikutnya():03d}"
        transaksi = Peminjaman(kode, pengguna, alat, tanggal_pinjam, tanggal_kembali)
        self.__db.tambah_peminjaman(
            kode, pengguna.get_id_pengguna(), alat.get_kode(),
            tanggal_pinjam.isoformat(), tanggal_kembali.isoformat(),
            transaksi.get_status())
        return transaksi

    def proses_pengajuan(self, transaksi, disetujui, alasan=None):
        if transaksi.get_status() != "Menunggu Persetujuan":
            raise ValueError("Pengajuan ini sudah diproses.")
        if disetujui:
            terkini = self.__db.ambil_alat(transaksi.get_alat().get_kode())
            if terkini["status"] != "Tersedia":
                raise ValueError("Alat sudah tidak tersedia.")
            transaksi.get_alat().set_status("Dipinjam")
            transaksi.setujui()
            self.__simpan_alat(transaksi.get_alat())
        else:
            transaksi.tolak(alasan)  # wajib beralasan (divalidasi di model)
        self.__db.ubah_status_peminjaman(
            transaksi.get_id(), transaksi.get_status(), transaksi.get_alasan_penolakan())

    def proses_pengembalian(self, transaksi, kondisi, tanggal=None):
        """Mencatat pengembalian alat dan menghitung denda jika terlambat."""
        if transaksi.get_status() != "Disetujui":
            raise ValueError("Hanya peminjaman yang disetujui yang dapat dikembalikan.")
        transaksi.get_alat().set_kondisi(kondisi)  # divalidasi oleh model Alat
        # Alat yang rusak tidak langsung bisa dipinjam lagi: masuk status Perbaikan.
        transaksi.get_alat().set_status("Tersedia" if kondisi == "Baik" else "Perbaikan")
        transaksi.catat_pengembalian(tanggal)
        self.__simpan_alat(transaksi.get_alat())
        self.__db.catat_pengembalian(
            transaksi.get_id(),
            transaksi.get_tanggal_dikembalikan().isoformat(),
            transaksi.get_denda(),
            transaksi.get_status())

    def get_daftar_kondisi(self):
        """Pilihan kondisi alat saat pengembalian (untuk dropdown UI)."""
        return list(Alat.DAFTAR_KONDISI)

    def tandai_diperbaiki(self, alat):
        """Alat selesai diperbaiki: kembali Tersedia dengan kondisi Baik."""
        if alat.get_status() != "Perbaikan":
            raise ValueError("Alat ini tidak sedang dalam perbaikan.")
        alat.set_kondisi("Baik")
        alat.set_status("Tersedia")
        self.__simpan_alat(alat)

    # ------------------------------------------------------------------
    # Pembayaran
    # ------------------------------------------------------------------
    def get_metode_pembayaran(self):
        """Daftar nama metode pembayaran yang tersedia (untuk dropdown UI)."""
        return list(self.KELAS_METODE)

    def get_pembayaran(self, transaksi):
        """Mengembalikan objek Pembayaran jika sudah dibayar, jika belum None."""
        baris = self.__db.ambil_pembayaran(transaksi.get_id())
        if not baris:
            return None
        return self.__bentuk_pembayaran(
            baris["id_bayar"], transaksi, baris["metode"],
            date.fromisoformat(baris["tanggal_bayar"]))

    def pratinjau_pembayaran(self, transaksi, metode):
        """Menghitung biaya admin & total tanpa menyimpan ke database."""
        return self.__bentuk_pembayaran("-", transaksi, metode, date.today())

    def bayar(self, transaksi, metode):
        if transaksi.get_status() != "Dikembalikan":
            raise ValueError("Alat harus dikembalikan dulu sebelum membayar.")
        if self.__db.ambil_pembayaran(transaksi.get_id()):
            raise ValueError("Peminjaman ini sudah lunas.")
        kode = f"BYR{self.__db.nomor_pembayaran_berikutnya():03d}"
        pembayaran = self.__bentuk_pembayaran(kode, transaksi, metode, date.today())
        self.__db.tambah_pembayaran(
            kode, transaksi.get_id(), pembayaran.get_metode(),
            pembayaran.hitung_total_dibayar(), pembayaran.get_tanggal().isoformat())
        return pembayaran