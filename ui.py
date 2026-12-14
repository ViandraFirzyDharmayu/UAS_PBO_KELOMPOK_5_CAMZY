"""Antarmuka desktop CAMZY menggunakan Tkinter."""
import tkinter as tk
from tkinter import ttk, messagebox, simpledialog
from datetime import date, timedelta
from services import CamzyService


NAVY = "#202D70"
CYAN = "#C9EEF7"
BLUE = "#25A9E8"
WHITE = "#FFFFFF"
BG = "#F3F8FC"
TEXT = "#1D2948"
MUTED = "#68758F"
GREEN = "#1F9D70"
RED = "#D9534F"


def rupiah(nilai):
    """Format angka menjadi rupiah, misalnya 450000 -> 'Rp 450.000'."""
    return "Rp " + f"{nilai:,}".replace(",", ".")


def teks_denda(transaksi):
    """Teks kolom denda: final jika sudah kembali, perkiraan jika masih terlambat."""
    if transaksi.get_status() == "Dikembalikan":
        return rupiah(transaksi.get_denda()) if transaksi.get_denda() else "-"
    if transaksi.get_status() == "Disetujui" and transaksi.hitung_hari_terlambat() > 0:
        return f"{rupiah(transaksi.hitung_denda())} (berjalan)"
    return "-"


def daftar_pengingat(transaksi_list):
    """Pesan peringatan untuk peminjaman aktif yang sudah/akan jatuh tempo.

    Mengembalikan list (teks, warna) agar peminjam tahu lebih dulu
    sebelum denda berjalan.
    """
    hasil = []
    hari_ini = date.today()
    for t in transaksi_list:
        if t.get_status() != "Disetujui":
            continue
        nama = f"{t.get_id()} ({t.get_alat().get_nama()})"
        sisa = (t.get_tanggal_kembali() - hari_ini).days
        if sisa < 0:
            hasil.append((f"{nama} terlambat {-sisa} hari. Denda berjalan "
                          f"{rupiah(t.hitung_denda())}, bertambah "
                          f"{rupiah(t.hitung_denda() // (-sisa))} setiap hari.", RED))
        elif sisa == 0:
            hasil.append((f"{nama} jatuh tempo HARI INI. Kembalikan hari ini agar tidak kena denda.", RED))
        elif sisa == 1:
            hasil.append((f"{nama} jatuh tempo besok ({t.get_tanggal_kembali()}).", "#C77D00"))
    return hasil


class CamzyApp:
    def __init__(self, root):
        self.root = root
        self.root.title("CAMZY | Sistem Peminjaman Alat Fotografi")
        self.root.geometry("1080x680")
        self.root.minsize(900, 600)
        self.root.configure(bg=BG)
        self.service = CamzyService()
        self.pengguna = None
        self.show_login()

    def teks_bayar(self, t):
        if t.get_status() != "Dikembalikan":
            return "-"
        p = self.service.get_pembayaran(t)
        return f"Lunas ({p.get_metode()})" if p else "Belum dibayar"

    def show_payment_dialog(self, t):
        dlg = tk.Toplevel(self.root)
        dlg.title(f"Pembayaran {t.get_id()}")
        dlg.configure(bg=WHITE, padx=24, pady=20)
        dlg.transient(self.root)
        dlg.grab_set()

        tk.Label(dlg, text=f"Biaya sewa : {rupiah(t.hitung_total_biaya())}\n"
                           f"Denda      : {rupiah(t.get_denda())}",
                 bg=WHITE, fg=TEXT, justify="left").pack(anchor="w")
        tk.Label(dlg, text="Metode pembayaran", bg=WHITE, fg=TEXT).pack(anchor="w", pady=(12, 2))
        metode_var = tk.StringVar(value="Tunai")
        ttk.Combobox(dlg, textvariable=metode_var, state="readonly", width=28,
                     values=list(self.service.KELAS_METODE)).pack()
        total_lbl = tk.Label(dlg, bg=WHITE, fg=NAVY, font=("Segoe UI", 11, "bold"), justify="left")
        total_lbl.pack(anchor="w", pady=12)

        def update_total(*_):
            p = self.service.pratinjau_pembayaran(t, metode_var.get())
            total_lbl.config(text=f"Biaya admin: {rupiah(p.hitung_biaya_admin())}\n"
                                  f"Total bayar: {rupiah(p.hitung_total_dibayar())}")
        metode_var.trace_add("write", update_total)
        update_total()

        def konfirmasi():
            try:
                p = self.service.bayar(t, metode_var.get())
            except ValueError as e:
                messagebox.showerror("Gagal", str(e), parent=dlg)
                return
            dlg.destroy()
            messagebox.showinfo("Pembayaran berhasil", p.info_ringkas())  # kontrak IRingkasan
            self.show_history()

        self.make_button(dlg, "Bayar Sekarang", konfirmasi, GREEN).pack(fill="x")

    def show_return_dialog(self, t):
        """Dialog admin: cek kondisi alat, lihat denda, lalu catat pengembalian."""
        if t.get_status() != "Disetujui":
            messagebox.showwarning("Tidak dapat dicatat",
                                   "Hanya peminjaman berstatus Disetujui yang dapat dikembalikan.")
            return
        denda = t.hitung_denda()
        dlg = tk.Toplevel(self.root)
        dlg.title(f"Catat Pengembalian {t.get_id()}")
        dlg.configure(bg=WHITE, padx=24, pady=20)
        dlg.transient(self.root)
        dlg.grab_set()

        tk.Label(dlg, text=f"{t.get_alat().get_nama()}  |  Peminjam: {t.get_peminjam().get_nama()}",
                 bg=WHITE, fg=NAVY, font=("Segoe UI", 11, "bold")).pack(anchor="w")
        tk.Label(dlg, bg=WHITE, fg=TEXT, justify="left", font=("Consolas", 10),
                 text=(f"\nBatas kembali : {t.get_tanggal_kembali()}\n"
                       f"Hari ini      : {date.today()}\n"
                       f"Terlambat     : {t.hitung_hari_terlambat()} hari\n\n"
                       f"Biaya sewa    : {rupiah(t.hitung_total_biaya())}\n"
                       f"Denda         : {rupiah(denda)}\n"
                       f"Total bayar   : {rupiah(t.hitung_total_biaya() + denda)}")
                 ).pack(anchor="w")

        tk.Label(dlg, text="Kondisi alat saat dikembalikan", bg=WHITE, fg=TEXT).pack(anchor="w", pady=(14, 2))
        kondisi_var = tk.StringVar(value="Baik")
        ttk.Combobox(dlg, textvariable=kondisi_var, state="readonly", width=28,
                     values=self.service.get_daftar_kondisi()).pack(anchor="w")
        tk.Label(dlg, text="Kondisi selain Baik membuat alat masuk status Perbaikan.",
                 bg=WHITE, fg=MUTED, font=("Segoe UI", 8)).pack(anchor="w", pady=(4, 14))

        def simpan():
            try:
                self.service.proses_pengembalian(t, kondisi_var.get())
            except ValueError as e:
                messagebox.showerror("Gagal", str(e), parent=dlg)
                return
            dlg.destroy()
            messagebox.showinfo("Pengembalian dicatat",
                                f"{t.info_ringkas()}\n"
                                f"Alat: {t.get_alat().info_ringkas()}")  # kontrak IRingkasan
            self.show_admin()

        self.make_button(dlg, "Simpan Pengembalian", simpan, NAVY).pack(fill="x")

    def clear(self):
        # Lepas binding global dari halaman sebelumnya; kalau tidak, Enter/scroll mouse
        # masih memanggil fungsi untuk widget yang sudah dihancurkan (error di terminal).
        self.root.unbind("<Return>")
        self.root.unbind_all("<MouseWheel>")
        for widget in self.root.winfo_children():
            widget.destroy()

    def make_button(self, parent, text, command, color=BLUE):
        return tk.Button(parent, text=text, command=command, bg=color, fg=WHITE,
                         activebackground=NAVY, activeforeground=WHITE,
                         relief="flat", cursor="hand2", font=("Segoe UI", 10, "bold"),
                         padx=14, pady=8)

    def show_login(self, username_awal=None):
        self.clear()
        panel = tk.Frame(self.root, bg=NAVY)
        panel.pack(fill="both", expand=True)
        card = tk.Frame(panel, bg=WHITE, padx=42, pady=35)
        card.place(relx=.5, rely=.5, anchor="center")
        tk.Label(card, text="CAMZY", bg=WHITE, fg=NAVY, font=("Segoe UI", 30, "bold")).pack()
        tk.Label(card, text="Sistem Peminjaman Alat Fotografi", bg=WHITE, fg=MUTED).pack(pady=(0, 22))
        tk.Label(card, text="Username", bg=WHITE, fg=TEXT).pack(anchor="w")
        self.username = ttk.Entry(card, width=34)
        self.username.pack(ipady=6, pady=(4, 12))
        if username_awal:  # terisi otomatis hanya setelah pendaftaran berhasil
            self.username.insert(0, username_awal)
        tk.Label(card, text="Password", bg=WHITE, fg=TEXT).pack(anchor="w")
        self.password = ttk.Entry(card, width=34, show="*")
        self.password.pack(ipady=6, pady=(4, 16))
        (self.password if username_awal else self.username).focus_set()
        self.make_button(card, "MASUK", self.do_login, NAVY).pack(fill="x")
        tk.Button(card, text="Belum punya akun? Daftar", command=self.show_register,
                  bg=WHITE, fg=BLUE, activebackground=WHITE, activeforeground=NAVY,
                  relief="flat", cursor="hand2", bd=0).pack(pady=(10, 0))
        self.root.bind("<Return>", lambda _event: self.do_login())

    def show_register(self):
        self.clear()
        panel = tk.Frame(self.root, bg=NAVY)
        panel.pack(fill="both", expand=True)
        card = tk.Frame(panel, bg=WHITE, padx=42, pady=30)
        card.place(relx=.5, rely=.5, anchor="center")
        tk.Label(card, text="Daftar Akun", bg=WHITE, fg=NAVY, font=("Segoe UI", 24, "bold")).pack()
        tk.Label(card, text="Akun baru terdaftar sebagai Peminjam", bg=WHITE, fg=MUTED).pack(pady=(0, 16))
        kolom = {}
        for kunci, label, sembunyi in [("nama", "Nama lengkap", False), ("username", "Username", False),
                                       ("password", "Password (min. 5 karakter)", True),
                                       ("konfirmasi", "Ulangi password", True)]:
            tk.Label(card, text=label, bg=WHITE, fg=TEXT).pack(anchor="w")
            entri = ttk.Entry(card, width=34, show="*" if sembunyi else "")
            entri.pack(ipady=6, pady=(4, 10))
            kolom[kunci] = entri
        kolom["nama"].focus_set()

        def kirim():
            try:
                baru = self.service.daftar(kolom["nama"].get(), kolom["username"].get(),
                                           kolom["password"].get(), kolom["konfirmasi"].get())
            except ValueError as e:
                messagebox.showerror("Pendaftaran gagal", str(e))
                return
            messagebox.showinfo("Berhasil", f"Akun '{baru.get_nama()}' dibuat. Silakan masuk.")
            self.show_login(kolom["username"].get().strip().lower())

        self.make_button(card, "DAFTAR", kirim, NAVY).pack(fill="x", pady=(6, 0))
        tk.Button(card, text="Kembali ke login", command=self.show_login,
                  bg=WHITE, fg=BLUE, activebackground=WHITE, activeforeground=NAVY,
                  relief="flat", cursor="hand2", bd=0).pack(pady=(10, 0))
        self.root.bind("<Return>", lambda _event: kirim())

    def do_login(self):
        user = self.service.login(self.username.get(), self.password.get())
        if not user:
            messagebox.showerror("Login gagal", "Username atau password salah.")
            return
        self.pengguna = user
        self.show_dashboard()

    def shell(self, active):
        self.clear()
        sidebar = tk.Frame(self.root, bg=NAVY, width=220)
        sidebar.pack(side="left", fill="y")
        sidebar.pack_propagate(False)
        tk.Label(sidebar, text="CAMZY", bg=NAVY, fg=CYAN, font=("Segoe UI", 25, "bold")).pack(anchor="w", padx=22, pady=(25, 4))
        tk.Label(sidebar, text="Peminjaman Alat Fotografi", bg=NAVY, fg=WHITE, font=("Segoe UI", 8)).pack(anchor="w", padx=23, pady=(0, 25))
        menu = [("Dashboard", self.show_dashboard), ("Katalog Alat", self.show_catalog)]
        if self.pengguna.get_hak_akses() == "Peminjam":
            menu.append(("Pengajuan", self.show_loan_form))  # admin tidak meminjam alat
        menu.append(("Riwayat", self.show_history))
        if self.pengguna.get_hak_akses() == "Admin":
            menu.append(("Kelola Pengajuan", self.show_admin))
        for label, action in menu:
            tk.Button(sidebar, text=label, command=action, anchor="w", bg="#34458E" if label == active else NAVY,
                      fg=WHITE, activebackground="#34458E", relief="flat", cursor="hand2",
                      padx=22, pady=12).pack(fill="x", padx=10, pady=2)
        tk.Button(sidebar, text="Keluar", command=self.show_login, bg="#34458E", fg=WHITE,
                  relief="flat", cursor="hand2", padx=20, pady=10).pack(side="bottom", fill="x", padx=12, pady=18)
        self.main = tk.Frame(self.root, bg=BG)
        self.main.pack(side="right", fill="both", expand=True)
        header = tk.Frame(self.main, bg=WHITE, height=55)
        header.pack(fill="x")
        header.pack_propagate(False)
        tk.Label(header, text=f"{self.pengguna.get_nama()} • {self.pengguna.get_hak_akses()}",
                 bg=WHITE, fg=TEXT, font=("Segoe UI", 10, "bold")).pack(side="right", padx=22)

    def title(self, text, subtitle=""):
        tk.Label(self.main, text=text, bg=BG, fg=TEXT, font=("Segoe UI", 22, "bold")).pack(anchor="w", padx=28, pady=(22, 2))
        tk.Label(self.main, text=subtitle, bg=BG, fg=MUTED).pack(anchor="w", padx=29, pady=(0, 15))

    def show_dashboard(self):
        self.shell("Dashboard")
        self.title("Dashboard", "Ringkasan sistem peminjaman alat fotografi.")
        tools = self.service.get_daftar_alat()
        loans = self.service.get_daftar_peminjaman(self.pengguna)
        stats = tk.Frame(self.main, bg=BG)
        stats.pack(fill="x", padx=22)
        values = [("Total Alat", len(tools)), ("Tersedia", sum(a.get_status() == "Tersedia" for a in tools)),
                  ("Peminjaman Saya" if self.pengguna.get_hak_akses() == "Peminjam" else "Total Pengajuan", len(loans))]
        for label, value in values:
            box = tk.Frame(stats, bg=WHITE, padx=20, pady=18)
            box.pack(side="left", fill="x", expand=True, padx=6)
            tk.Label(box, text=label, bg=WHITE, fg=MUTED).pack(anchor="w")
            tk.Label(box, text=str(value), bg=WHITE, fg=NAVY, font=("Segoe UI", 26, "bold")).pack(anchor="w")
        if self.pengguna.get_hak_akses() == "Peminjam":
            pengingat = daftar_pengingat(loans)
            if pengingat:
                box = tk.Frame(self.main, bg=WHITE, padx=22, pady=14,
                               highlightthickness=1, highlightbackground="#E1E8F0")
                box.pack(fill="x", padx=28, pady=(18, 0))
                tk.Label(box, text="Pengingat Pengembalian", bg=WHITE, fg=TEXT,
                         font=("Segoe UI", 12, "bold")).pack(anchor="w")
                for teks, warna in pengingat:
                    tk.Label(box, text="• " + teks, bg=WHITE, fg=warna, justify="left",
                             wraplength=760).pack(anchor="w", pady=(4, 0))
        intro = tk.Frame(self.main, bg=WHITE, padx=22, pady=22)
        intro.pack(fill="x", padx=28, pady=22)
        tk.Label(intro, text="Selamat datang di CAMZY", bg=WHITE, fg=TEXT,
                 font=("Segoe UI", 16, "bold")).pack(anchor="w")
        tk.Label(intro, text=("Pilih menu Katalog Alat untuk melihat alat dan mengajukan peminjaman."
                      if self.pengguna.get_hak_akses() == "Peminjam"
                      else "Pilih menu Kelola Pengajuan untuk memproses pengajuan dan pengembalian alat."),
                 bg=WHITE, fg=MUTED).pack(anchor="w", pady=8)
        self.make_button(intro, "Buka Katalog", self.show_catalog).pack(anchor="w")

    def show_catalog(self):
        self.shell("Katalog Alat")
        self.title("Katalog Alat", "Cari dan lihat ketersediaan alat fotografi.")
        bar = tk.Frame(self.main, bg=BG)
        bar.pack(fill="x", padx=28, pady=(0, 10))
        self.search_var = tk.StringVar()
        ttk.Entry(bar, textvariable=self.search_var, width=30).pack(side="left", ipady=5)
        self.category_var = tk.StringVar(value="Semua")
        ttk.Combobox(bar, textvariable=self.category_var, values=["Semua", "Kamera", "Lensa", "Tripod"],
                     state="readonly", width=13).pack(side="left", padx=8)
        self.make_button(bar, "Cari", self.refresh_catalog).pack(side="left")
        wrap = tk.Frame(self.main, bg=BG)
        wrap.pack(fill="both", expand=True, padx=24, pady=(0, 15))
        self.canvas = tk.Canvas(wrap, bg=BG, highlightthickness=0)
        scroll = ttk.Scrollbar(wrap, orient="vertical", command=self.canvas.yview)
        self.canvas.configure(yscrollcommand=scroll.set)
        scroll.pack(side="right", fill="y")
        self.canvas.pack(side="left", fill="both", expand=True)
        self.catalog_frame = tk.Frame(self.canvas, bg=BG)
        self.window_id = self.canvas.create_window((0, 0), window=self.catalog_frame, anchor="nw")
        self.catalog_frame.bind("<Configure>", lambda _e: self.canvas.configure(scrollregion=self.canvas.bbox("all")))
        self.canvas.bind("<Configure>", lambda e: self.canvas.itemconfigure(self.window_id, width=e.width))
        self.canvas.bind_all("<MouseWheel>", lambda e: self.canvas.yview_scroll(int(-e.delta / 120), "units"))
        self.refresh_catalog()

    def refresh_catalog(self):
        for w in self.catalog_frame.winfo_children():
            w.destroy()
        query = self.search_var.get().lower()
        category = self.category_var.get()
        for index, alat in enumerate(self.service.get_daftar_alat()):
            name = alat.get_nama()
            kind = type(alat).__name__
            if category != "Semua" and category != kind:
                continue
            if query and query not in name.lower() and query not in alat.get_kode().lower():
                continue
            card = tk.Frame(self.catalog_frame, bg=WHITE, padx=18, pady=14, highlightthickness=1, highlightbackground="#E1E8F0")
            card.grid(row=index // 2, column=index % 2, sticky="nsew", padx=7, pady=7)
            tk.Label(card, text=kind.upper(), bg=CYAN, fg=NAVY, padx=8, pady=3).pack(anchor="w")
            tk.Label(card, text=name, bg=WHITE, fg=TEXT, font=("Segoe UI", 14, "bold")).pack(anchor="w", pady=(8, 2))
            tk.Label(card, text=f"{alat.get_kode()} • {alat.get_status()} • Kondisi: {alat.get_kondisi()}",
                     bg=WHITE, fg=GREEN if alat.get_status() == "Tersedia" else RED).pack(anchor="w")
            if self.pengguna.get_hak_akses() == "Admin":
                if alat.get_status() == "Perbaikan":
                    self.make_button(card, "Selesai Diperbaiki", lambda a=alat: self.selesai_perbaikan(a),
                                     GREEN).pack(anchor="e", pady=(10, 0))
            else:
                self.make_button(card, "Ajukan", lambda selected=alat: self.show_loan_form(selected),
                                 NAVY).pack(anchor="e", pady=(10, 0))
            self.catalog_frame.grid_columnconfigure(index % 2, weight=1)
        self.catalog_frame.update_idletasks()
        self.canvas.configure(scrollregion=self.canvas.bbox("all"))
        self.canvas.yview_moveto(0)

    def selesai_perbaikan(self, alat):
        """Admin menandai alat yang tadinya rusak sudah selesai diperbaiki."""
        try:
            self.service.tandai_diperbaiki(alat)
        except ValueError as e:
            messagebox.showerror("Gagal", str(e))
            return
        self.refresh_catalog()

    def show_loan_form(self, selected=None):
        self.shell("Pengajuan")
        self.title("Pengajuan Peminjaman", "Pilih alat dan tentukan tanggal peminjaman.")
        form = tk.Frame(self.main, bg=WHITE, padx=25, pady=22)
        form.pack(anchor="nw", padx=28)
        available = [a for a in self.service.get_daftar_alat() if a.get_status() == "Tersedia"]
        if not available:
            tk.Label(form, text="Tidak ada alat yang tersedia.", bg=WHITE, fg=RED).pack()
            return
        names = [a.get_nama() for a in available]
        # Bandingkan lewat kode alat (objek hasil query baru tidak sama dengan objek lama).
        selected_name = next((a.get_nama() for a in available
                              if selected and a.get_kode() == selected.get_kode()), names[0])
        tk.Label(form, text="Alat", bg=WHITE, fg=TEXT).grid(row=0, column=0, sticky="w", pady=8)
        tool_var = tk.StringVar(value=selected_name)
        ttk.Combobox(form, textvariable=tool_var, values=names, state="readonly", width=32).grid(row=0, column=1, padx=12)
        tk.Label(form, text="Tanggal pinjam (YYYY-MM-DD)", bg=WHITE, fg=TEXT).grid(row=1, column=0, sticky="w", pady=8)
        start_var = tk.StringVar(value=date.today().isoformat())
        ttk.Entry(form, textvariable=start_var, width=35).grid(row=1, column=1, padx=12)
        tk.Label(form, text="Tanggal kembali (YYYY-MM-DD)", bg=WHITE, fg=TEXT).grid(row=2, column=0, sticky="w", pady=8)
        end_var = tk.StringVar(value=(date.today() + timedelta(days=1)).isoformat())
        ttk.Entry(form, textvariable=end_var, width=35).grid(row=2, column=1, padx=12)

        def submit():
            try:
                alat = next(a for a in available if a.get_nama() == tool_var.get())
                try:
                    tgl_pinjam = date.fromisoformat(start_var.get().strip())
                    tgl_kembali = date.fromisoformat(end_var.get().strip())
                except ValueError:
                    raise ValueError("Format tanggal salah. Gunakan YYYY-MM-DD, contoh 2026-12-05.")
                transaction = self.service.ajukan_peminjaman(self.pengguna, alat, tgl_pinjam, tgl_kembali)
                messagebox.showinfo("Berhasil", f"Pengajuan {transaction.get_id()} dikirim.")
                self.show_history()
            except (ValueError, StopIteration) as error:
                messagebox.showerror("Tidak dapat mengajukan", str(error))
        tk.Label(form, text="Catatan: pengembalian setelah tanggal kembali dikenakan denda\n"
                            "50% dari tarif sewa per hari keterlambatan.",
                 bg=WHITE, fg=MUTED, justify="left", font=("Segoe UI", 8)).grid(
                     row=3, column=0, columnspan=2, sticky="w", pady=(8, 0))
        self.make_button(form, "Kirim Pengajuan", submit, NAVY).grid(row=4, column=1, sticky="e", pady=15)

    def show_history(self):
        self.shell("Riwayat")
        self.title("Riwayat Peminjaman", "Status transaksi peminjaman.")
        # Hanya peminjam yang punya tombol Bayar; admin melihat riwayat tanpa tombol aksi.
        self.loan_table(self.service.get_daftar_peminjaman(self.pengguna), admin=False,
                        boleh_bayar=self.pengguna.get_hak_akses() == "Peminjam")

    def show_admin(self):
        self.shell("Kelola Pengajuan")
        self.title("Kelola Pengajuan", "Admin menyetujui/menolak pengajuan dan mencatat pengembalian alat.")
        self.loan_table(self.service.get_daftar_peminjaman(), admin=True)

    def loan_table(self, transactions, admin, boleh_bayar=True):
        frame = tk.Frame(self.main, bg=WHITE, padx=14, pady=14)
        frame.pack(fill="both", expand=True, padx=28, pady=8)
        columns = ("id", "alat", "peminjam", "mulai", "kembali", "status", "denda", "bayar", "ket")
        tree = ttk.Treeview(frame, columns=columns, show="headings", height=12)
        titles = ["ID", "Alat", "Peminjam", "Tanggal Pinjam", "Tanggal Kembali",
                  "Status", "Denda", "Pembayaran", "Keterangan"]
        widths = [60, 110, 80, 95, 100, 100, 105, 110, 190]
        for col, title, width in zip(columns, titles, widths):
            tree.heading(col, text=title)
            tree.column(col, width=width, minwidth=60)
        for t in transactions:
            tree.insert("", "end", values=(t.get_id(), t.get_alat().get_nama(),
                         t.get_peminjam().get_nama(), t.get_tanggal_pinjam(),
                         t.get_tanggal_kembali(), t.get_status(), teks_denda(t),
                         self.teks_bayar(t), t.get_alasan_penolakan() or "-"))
        tree.pack(fill="both", expand=True)

        def selected_transaction():
            selection = tree.selection()
            if not selection:
                messagebox.showwarning("Pilih transaksi", "Pilih satu transaksi terlebih dahulu.")
                return None
            code = tree.item(selection[0], "values")[0]
            return next(t for t in transactions if t.get_id() == code)

        if admin:
            actions = tk.Frame(frame, bg=WHITE)
            actions.pack(anchor="e", pady=10)

            def approve():
                t = selected_transaction()
                if t:
                    try:
                        self.service.proses_pengajuan(t, True)
                        self.show_admin()
                    except ValueError as e:
                        messagebox.showerror("Gagal", str(e))

            def reject():
                t = selected_transaction()
                if not t:
                    return
                alasan = simpledialog.askstring(
                    "Tolak Pengajuan",
                    f"Alasan menolak {t.get_id()} ({t.get_alat().get_nama()}):",
                    parent=self.root)
                if alasan is None:  # dialog dibatalkan
                    return
                try:
                    self.service.proses_pengajuan(t, False, alasan)
                    self.show_admin()
                except ValueError as e:
                    messagebox.showerror("Gagal", str(e))

            self.make_button(actions, "Setujui", approve, GREEN).pack(side="left", padx=4)
            self.make_button(actions, "Tolak", reject, RED).pack(side="left", padx=4)

            def catat_kembali():
                t = selected_transaction()
                if t:
                    self.show_return_dialog(t)

            self.make_button(actions, "Catat Pengembalian", catat_kembali, NAVY).pack(side="left", padx=4)
        elif boleh_bayar:
            def pay_item():
                t = selected_transaction()
                if not t:
                    return
                if t.get_status() != "Dikembalikan":
                    messagebox.showwarning("Belum bisa dibayar",
                                           "Pembayaran bisa dilakukan setelah admin mencatat pengembalian alat.")
                    return
                if self.service.get_pembayaran(t):
                    messagebox.showinfo("Info", "Peminjaman ini sudah lunas.")
                    return
                self.show_payment_dialog(t)

            def ajukan_ulang():
                t = selected_transaction()
                if not t:
                    return
                if t.get_status() != "Ditolak":
                    messagebox.showwarning("Tidak dapat diajukan ulang",
                                           "Hanya pengajuan yang ditolak yang bisa diajukan ulang.")
                    return
                self.show_loan_form(t.get_alat())  # form terisi alat yang sama

            aksi = tk.Frame(frame, bg=WHITE)
            aksi.pack(anchor="e", pady=(10, 0))
            self.make_button(aksi, "Ajukan Ulang", ajukan_ulang, NAVY).pack(side="left", padx=4)
            self.make_button(aksi, "Bayar", pay_item, GREEN).pack(side="left", padx=4)