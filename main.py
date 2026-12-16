"""Titik awal aplikasi CAMZY."""
import tkinter as tk
from tkinter import ttk
from ui import CamzyApp


def main():
    root = tk.Tk()
    style = ttk.Style()
    try:
        style.theme_use("clam")
        style.configure("Treeview", rowheight=28)
        style.configure("Treeview.Heading", font=("Segoe UI", 9, "bold"))
    except tk.TclError:
        pass
    CamzyApp(root)
    root.mainloop()


if __name__ == "__main__":
    main()