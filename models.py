"""Model dan penerapan konsep OOP pada CAMZY."""
from abc import ABC, abstractmethod
from datetime import date
from interfaces import IRingkasan, IBiayaSewa, IPembayaran


class Pengguna(IRingkasan, ABC):
    """Abstract class untuk semua jenis pengguna (mengimplementasikan IRingkasan)."""

    def __init__(self, id_pengguna: str, nama: str, password: str):
        self.__id_pengguna = id_pengguna
        self.__nama = nama
        self.__password = password

    def get_nama(self):
        return self.__nama

    def get_id_pengguna(self):
        return self.__id_pengguna

    def verifikasi_password(self, password):
        return self.__password == password

    def info_ringkas(self):  # implementasi kontrak IRingkasan
        return f"{self.__id_pengguna} | {self.__nama} | {self.get_hak_akses()}"

    @abstractmethod
    def get_hak_akses(self):
        """Setiap jenis pengguna menentukan hak aksesnya sendiri."""


class Admin(Pengguna):
    """Kelas turunan Pengguna untuk admin."""

    def get_hak_akses(self):
        return "Admin"


class Peminjam(Pengguna):
    """Kelas turunan Pengguna untuk peminjam."""

    def get_hak_akses(self):
        return "Peminjam"


class Alat(IBiayaSewa, IRingkasan):
    """Abstract class untuk seluruh alat fotografi.

    Mengimplementasikan interface IBiayaSewa (hitung_biaya_sewa tetap abstrak,
    diisi Kamera/Lensa/Tripod) dan IRingkasan (sudah diisi di sini).
    """

    DAFTAR_STATUS = ("Tersedia", "Dipinjam", "Perbaikan")
    DAFTAR_KONDISI = ("Baik", "Rusak Ringan", "Rusak Berat")

    def __init__(self, kode: str, nama: str, status="Tersedia", kondisi="Baik"):
        self.__kode = kode
        self.__nama = nama
        self.__status = status
        self.__kondisi = kondisi

    def get_kode(self):
        return self.__kode

    def get_nama(self):
        return self.__nama

    def get_status(self):
        return self.__status

    def get_kondisi(self):
        return self.__kondisi

    def set_status(self, status):
        if status not in self.DAFTAR_STATUS:
            raise ValueError("Status alat tidak valid.")
        self.__status = status

    def set_kondisi(self, kondisi):
        if kondisi not in self.DAFTAR_KONDISI:
            raise ValueError("Kondisi alat tidak valid.")
        self.__kondisi = kondisi

    def info_ringkas(self):  # implementasi kontrak IRingkasan
        return f"{self.__kode} | {self.__nama} | {self.__status} | {self.__kondisi}"


class Kamera(Alat):
    TARIF_PER_HARI = 75000

    def hitung_biaya_sewa(self, hari):
        return self.TARIF_PER_HARI * hari


class Lensa(Alat):
    TARIF_PER_HARI = 35000

    def hitung_biaya_sewa(self, hari):
        return self.TARIF_PER_HARI * hari


class Tripod(Alat):
    TARIF_PER_HARI = 20000

    def hitung_biaya_sewa(self, hari):
        return self.TARIF_PER_HARI * hari


class Denda:
    """Menghitung denda keterlambatan pengembalian alat.

    Tarif denda per hari = persentase dari tarif sewa per hari alatnya,
    sehingga telat mengembalikan kamera lebih mahal daripada tripod.
    """
    PERSEN_TARIF = 0.5  # denda per hari = 50% dari tarif sewa per hari

    def __init__(self, tarif_sewa_per_hari: int):
        self.__tarif_per_hari = int(tarif_sewa_per_hari * self.PERSEN_TARIF)
        self.__jumlah = 0

    def get_tarif_per_hari(self):
        return self.__tarif_per_hari

    def get_jumlah(self):
        return self.__jumlah

    def hitung(self, hari_telat: int):
        """Mengembalikan total denda untuk sekian hari terlambat."""
        if hari_telat < 0:
            raise ValueError("Jumlah hari terlambat tidak boleh negatif.")
        self.__jumlah = self.__tarif_per_hari * hari_telat
        return self.__jumlah


class Peminjaman(IRingkasan):
    """Menyimpan data satu transaksi peminjaman (mengimplementasikan IRingkasan)."""

    def __init__(self, id_pinjam, peminjam, alat, tanggal_pinjam, tanggal_kembali):
        self.__id_pinjam = id_pinjam
        self.__peminjam = peminjam
        self.__alat = alat
        self.__tanggal_pinjam = tanggal_pinjam
        self.__tanggal_kembali = tanggal_kembali
        self.__status = "Menunggu Persetujuan"
        self.__tanggal_dikembalikan = None  # diisi saat alat dikembalikan
        self.__denda = 0                    # diisi saat alat dikembalikan
        self.__alasan_penolakan = None      # diisi jika pengajuan ditolak

    def get_id(self):
        return self.__id_pinjam

    def info_ringkas(self):  # implementasi kontrak IRingkasan
        return (f"{self.__id_pinjam} | {self.__alat.get_nama()} | "
                f"{self.__peminjam.get_nama()} | {self.__status}")

    def get_peminjam(self):
        return self.__peminjam

    def get_alat(self):
        return self.__alat

    def get_tanggal_pinjam(self):
        return self.__tanggal_pinjam

    def get_tanggal_kembali(self):
        return self.__tanggal_kembali

    def get_status(self):
        return self.__status

    def set_status(self, status):
        self.__status = status

    def get_alasan_penolakan(self):
        return self.__alasan_penolakan

    def set_alasan_penolakan(self, alasan):
        """Memulihkan alasan penolakan yang tersimpan di database."""
        self.__alasan_penolakan = alasan

    def setujui(self):
        self.__status = "Disetujui"
        self.__alasan_penolakan = None

    def tolak(self, alasan):
        """Menolak pengajuan; alasan wajib diisi agar peminjam tahu penyebabnya."""
        alasan = (alasan or "").strip()
        if not alasan:
            raise ValueError("Alasan penolakan wajib diisi.")
        self.__status = "Ditolak"
        self.__alasan_penolakan = alasan

    def hitung_durasi(self):
        return (self.__tanggal_kembali - self.__tanggal_pinjam).days

    def hitung_total_biaya(self):
        return self.__alat.hitung_biaya_sewa(self.hitung_durasi())

    def get_tanggal_dikembalikan(self):
        return self.__tanggal_dikembalikan

    def get_denda(self):
        return self.__denda

    def hitung_hari_terlambat(self, tanggal_acuan=None):
        """Jumlah hari lewat dari tanggal kembali (0 jika tidak terlambat).

        Jika tanggal_acuan tidak diisi, dipakai tanggal hari ini.
        """
        acuan = tanggal_acuan or date.today()
        return max((acuan - self.__tanggal_kembali).days, 0)

    def hitung_denda(self, tanggal_acuan=None):
        """Denda berdasarkan tarif sewa 1 hari alat (polimorfisme: beda per alat)."""
        hari_telat = self.hitung_hari_terlambat(tanggal_acuan)
        return Denda(self.__alat.hitung_biaya_sewa(1)).hitung(hari_telat)

    def hitung_total_bayar(self):
        return self.hitung_total_biaya() + self.__denda

    def catat_pengembalian(self, tanggal=None):
        """Mencatat pengembalian: tanggal aktual, denda final, dan status."""
        tanggal = tanggal or date.today()
        self.__denda = self.hitung_denda(tanggal)
        self.__tanggal_dikembalikan = tanggal
        self.__status = "Dikembalikan"

    def set_data_pengembalian(self, tanggal, denda):
        """Memulihkan data pengembalian yang tersimpan di database."""
        self.__tanggal_dikembalikan = tanggal
        self.__denda = denda


class Pembayaran(IPembayaran, IRingkasan):
    """Abstract class untuk pembayaran satu peminjaman.

    Menyimpan atribut dan implementasi bersama, serta mengimplementasikan
    interface IPembayaran dan IRingkasan. get_metode() sengaja dibiarkan abstrak
    sehingga Pembayaran tidak bisa dibuat langsung; Tunai/Transfer/EWallet mengisinya.
    """

    def __init__(self, id_bayar, id_pinjam, tagihan, tanggal):
        self.__id_bayar = id_bayar
        self.__id_pinjam = id_pinjam
        self.__tagihan = tagihan      # sewa + denda
        self.__tanggal = tanggal

    def get_id(self):
        return self.__id_bayar

    def get_id_pinjam(self):
        return self.__id_pinjam

    def get_tagihan(self):
        return self.__tagihan

    def get_tanggal(self):
        return self.__tanggal

    # get_metode() masih abstrak (kontrak IPembayaran), diisi oleh turunan.

    def hitung_biaya_admin(self):  # concrete method: default tanpa biaya admin
        return 0

    def info_ringkas(self):  # implementasi kontrak IRingkasan
        return (f"{self.__id_bayar} | {self.__id_pinjam} | {self.get_metode()} | "
                f"Rp {self.hitung_total_dibayar():,}".replace(",", "."))

    def hitung_total_dibayar(self):
        return self.__tagihan + self.hitung_biaya_admin()


class Tunai(Pembayaran):
    def get_metode(self):
        return "Tunai"


class Transfer(Pembayaran):
    def get_metode(self):
        return "Transfer Bank"

    def hitung_biaya_admin(self):
        return 2500


class EWallet(Pembayaran):
    def get_metode(self):
        return "E-Wallet"

    def hitung_biaya_admin(self):
        return int(self.get_tagihan() * 0.01)  # 1%