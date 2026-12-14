CAMZY - SISTEM PEMINJAMAN ALAT FOTOGRAFI
Project UAS Pemrograman Berorientasi Objek (PBO) - Kelompok 5

ISI FOLDER
- main.py      : titik awal, menjalankan aplikasi
- ui.py        : antarmuka Tkinter (class CamzyApp)
- services.py  : logika aplikasi (class CamzyService): login, daftar akun, pengajuan,
                 persetujuan, pengembalian, perbaikan alat, dan pembayaran
- interfaces.py: interface (kontrak): IRingkasan, IBiayaSewa, IPembayaran
- models.py    : class model OOP (Pengguna, Admin, Peminjam, Alat, Kamera, Lensa, Tripod,
                 Peminjaman, Denda, Pembayaran, Tunai, Transfer, EWallet)
- database.py  : penyimpanan data SQLite (class Database)
- camzy.db     : file database, dibuat otomatis saat aplikasi pertama kali dijalankan

CARA MENJALANKAN
1. Pastikan Python 3 terpasang (Tkinter dan SQLite sudah bawaan Python).
2. Buka folder proyek di VS Code, lalu buka Terminal.
3. Jalankan: python main.py
Tidak perlu instalasi library tambahan, XAMPP, ataupun phpMyAdmin.

AKUN AWAL (dibuat otomatis saat database kosong)
- Admin    : admin / 12345
- Peminjam : bintang / 12345
Akun peminjam baru bisa dibuat lewat tombol "Belum punya akun? Daftar" di halaman login.
Akun yang mendaftar selalu berperan Peminjam; admin tidak bisa dibuat dari form pendaftaran.

FITUR
Peminjam:
- Melihat katalog alat (status dan kondisi), mencari berdasarkan nama/kode dan kategori
- Mengajukan peminjaman (alat, tanggal pinjam, tanggal kembali)
- Melihat riwayat, alasan penolakan, dan denda; mengajukan ulang pengajuan yang ditolak
- Membayar setelah alat dikembalikan (Tunai, Transfer Bank, atau E-Wallet)
- Pengingat jatuh tempo di dashboard
Admin:
- Menyetujui atau menolak pengajuan (penolakan wajib disertai alasan)
- Mencatat pengembalian alat beserta kondisinya; denda dihitung otomatis jika terlambat
- Alat yang dikembalikan dalam kondisi rusak masuk status Perbaikan, lalu ditandai
  "Selesai Diperbaiki" dari Katalog Alat

ALUR PEMINJAMAN
Login -> lihat katalog -> ajukan peminjaman -> admin menyetujui/menolak ->
(jika disetujui) alat diserahkan, status Dipinjam -> alat dikembalikan ke admin ->
admin mencatat kondisi dan denda -> peminjam membayar -> riwayat tersimpan.

ATURAN BIAYA
- Tarif sewa per hari : Kamera Rp75.000, Lensa Rp35.000, Tripod Rp20.000
- Denda terlambat     : 50% dari tarif sewa per hari, dikali jumlah hari terlambat
- Biaya admin bayar   : Tunai Rp0, Transfer Bank Rp2.500, E-Wallet 1% dari tagihan
- Total bayar         : biaya sewa + denda + biaya admin metode pembayaran

BAGIAN OOP UNTUK DITUNJUKKAN KE DOSEN (semua di models.py kecuali disebut lain)
1. Encapsulation
   Atribut dibuat private (awalan __), diakses lewat getter/setter.
   - Pengguna: __password   - Alat: __status, __kondisi
   - Peminjaman: __status, __denda, __alasan_penolakan
   Setter memvalidasi nilai: Alat.set_status() dan set_kondisi() hanya menerima nilai
   di DAFTAR_STATUS / DAFTAR_KONDISI; Peminjaman.tolak() mewajibkan alasan.
   Di database.py dan services.py, koneksi dan helper juga private (__koneksi, __db).
2. Inheritance
   - Admin(Pengguna), Peminjam(Pengguna)
   - Kamera(Alat), Lensa(Alat), Tripod(Alat)
   - Tunai(Pembayaran), Transfer(Pembayaran), EWallet(Pembayaran)
3. Polymorphism
   - Overriding: hitung_biaya_sewa() (Kamera/Lensa/Tripod), get_hak_akses()
     (Admin/Peminjam), get_metode() dan hitung_biaya_admin() (Tunai/Transfer/EWallet).
     Satu pemanggilan menghasilkan perilaku berbeda sesuai class objeknya.
   - Overloading (gaya Python, lewat parameter default): catat_pengembalian(tanggal=None),
     hitung_hari_terlambat(tanggal_acuan=None), hitung_denda(tanggal_acuan=None).
4. Abstraction
   a. Abstract class (models.py): Pengguna, Alat, dan Pembayaran tidak bisa dibuat
      objeknya langsung (TypeError). Isinya campuran:
      - method abstrak : get_hak_akses() (Pengguna), hitung_biaya_sewa() (Alat),
                         get_metode() (Pembayaran)
      - method konkret : info_ringkas(), hitung_total_dibayar(), hitung_biaya_admin()
                         (default 0), getter/setter
      - atribut + constructor yang dipakai bersama oleh turunannya
   b. Interface (interfaces.py): ABC yang SEMUA method-nya abstrak (tanpa atribut,
      constructor, atau isi method), berfungsi sebagai kontrak.
      - IRingkasan  : info_ringkas()  -> Pengguna, Alat, Peminjaman, Pembayaran
                      (class yang tidak berhubungan, tetapi punya perilaku yang sama;
                      dipakai di pesan sukses pembayaran dan pengembalian di ui.py)
      - IBiayaSewa  : hitung_biaya_sewa(hari) -> Alat (diisi Kamera/Lensa/Tripod)
      - IPembayaran : get_metode(), hitung_biaya_admin(), hitung_total_dibayar()
                      -> Pembayaran (diisi Tunai/Transfer/EWallet)
      Satu class boleh mengimplementasikan beberapa interface sekaligus, misalnya
      Alat(IBiayaSewa, IRingkasan). Class yang lupa mengisi method kontrak tidak bisa
      dibuat objeknya.
   c. Abstract class vs interface: Pembayaran adalah abstract class (punya atribut dan
      method konkret) yang sekaligus mengimplementasikan interface IPembayaran.
5. Relasi antar class
   Peminjaman (mengimplementasikan IRingkasan) menyimpan objek Pengguna dan Alat
   (asosiasi) serta memakai class Denda untuk menghitung denda. Pembayaran terhubung ke Peminjaman lewat id_pinjam.
6. Struktur data pendukung
   - list : daftar alat dan riwayat peminjaman
   - dict : KELAS_ALAT, KELAS_PENGGUNA, KELAS_METODE di services.py memetakan teks di
     database menjadi class model (menambah metode pembayaran cukup menambah satu class
     dan satu baris di KELAS_METODE).

ARSITEKTUR (lihat class_diagram_model.png dan class_diagram_arsitektur.png)
ui.py (CamzyApp) -> services.py (CamzyService) -> database.py (Database) -> camzy.db
CamzyService membangun objek dari models.py; ui.py tidak mengakses database langsung.

DATABASE (SQLite)
Tabel: pengguna, alat, peminjaman, pembayaran. Password disimpan sebagai hash SHA-256.
Untuk mereset data, hapus camzy.db lalu jalankan ulang aplikasi.