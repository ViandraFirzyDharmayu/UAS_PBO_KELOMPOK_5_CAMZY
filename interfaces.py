"""Interface (kontrak) CAMZY.

Di Python, interface dibuat dengan ABC yang SELURUH method-nya abstrak:
tanpa atribut, tanpa constructor, dan tanpa method yang sudah berisi.
Class yang menyatakan diri mengimplementasikan interface WAJIB menyediakan
semua method-nya, kalau tidak objeknya tidak bisa dibuat (TypeError).

Bedanya dengan abstract class (lihat Pengguna, Alat, Pembayaran di models.py):
abstract class boleh punya atribut dan method konkret sebagai implementasi
bersama, sedangkan interface hanya berisi kontrak.
"""
from abc import ABC, abstractmethod


class IRingkasan(ABC):
    """Kontrak: objek dapat menampilkan ringkasan dirinya sebagai teks satu baris.

    Dipakai class yang TIDAK berhubungan lewat pewarisan
    (Pengguna, Alat, Peminjaman, Pembayaran), tetapi punya perilaku yang sama.
    """

    @abstractmethod
    def info_ringkas(self):
        """Mengembalikan teks ringkas objek (str)."""


class IBiayaSewa(ABC):
    """Kontrak: sesuatu yang dapat disewa dan dihitung biaya sewanya."""

    @abstractmethod
    def hitung_biaya_sewa(self, hari: int):
        """Mengembalikan biaya sewa (rupiah) untuk sekian hari."""


class IPembayaran(ABC):
    """Kontrak: metode pembayaran yang dapat dihitung biaya admin dan totalnya."""

    @abstractmethod
    def get_metode(self):
        """Nama metode pembayaran."""

    @abstractmethod
    def hitung_biaya_admin(self):
        """Biaya admin metode pembayaran (rupiah)."""

    @abstractmethod
    def hitung_total_dibayar(self):
        """Total yang harus dibayar: tagihan ditambah biaya admin (rupiah)."""