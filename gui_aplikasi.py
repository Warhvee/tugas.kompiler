"""
KOMPILER NUSANTARA — APLIKASI DESKTOP (GUI)

Tampilan window desktop modern (BUKAN browser/HTML/localhost) untuk
menjalankan Kompiler Nusantara. Dibangun dengan CustomTkinter, sebuah
library Python untuk membuat aplikasi desktop asli yang berjalan sebagai
JENDELA PROGRAM (native window), sama seperti aplikasi desktop lain di
Windows (Notepad, VLC, dll) — bukan halaman web yang dibuka di browser.

Semua logic compiler (Fase 1-6, 14 menu contoh, mode tulis kode sendiri)
TIDAK DIUBAH SAMA SEKALI — file ini hanya membungkus fungsi `kompilasi()`
dari main.py dan menampilkan hasilnya di jendela GUI, plus menambahkan
tombol untuk MENYIMPAN/MENGUNDUH hasil kompilasi sebagai file .txt.

Cara menjalankan:
    python gui_aplikasi.py

Untuk dijadikan file .exe (di komputer Windows), lihat PANDUAN_EXE.md
yang disertakan bersama proyek ini.
"""

import sys
import os
import io
import re
import contextlib
from datetime import datetime

sys.path.insert(0, os.path.dirname(__file__))

import customtkinter as ctk
from tkinter import filedialog, messagebox

# Import logic compiler ASLI — tidak ada satu baris pun yang diubah.
import main as kompiler_core


# ── Konfigurasi tampilan ───────────────────────────────────────────────────────

ctk.set_appearance_mode("dark")
ctk.set_default_color_theme("dark-blue")

WARNA_LATAR        = "#1a1a2e"
WARNA_PANEL        = "#22223b"
WARNA_AKSEN        = "#f5a623"      # kuning/oranye Nusantara
WARNA_AKSEN_HOVER  = "#d4881a"
WARNA_HIJAU        = "#4ade80"
WARNA_MERAH        = "#f87171"
WARNA_BIRU         = "#60a5fa"
WARNA_TEKS         = "#e0e0e0"
WARNA_TEKS_REDUP   = "#9ca3af"

FONT_JUDUL   = ("Segoe UI", 22, "bold")
FONT_SUBJUDUL= ("Segoe UI", 12)
FONT_LABEL   = ("Segoe UI", 13, "bold")
FONT_KODE    = ("Consolas", 12)
FONT_OUTPUT  = ("Consolas", 11)
FONT_TOMBOL  = ("Segoe UI", 13, "bold")


def bersihkan_kode_ansi(teks: str) -> str:
    """Hapus seluruh kode warna ANSI terminal (\\033[...) dari teks output."""
    return re.sub(r'\033\[[0-9;]*m', '', teks)


class AplikasiKompilerNusantara(ctk.CTk):
    """Jendela utama aplikasi desktop Kompiler Nusantara."""

    def __init__(self):
        super().__init__()

        self.title("Kompiler Nusantara v4.0 — Aplikasi Desktop")
        self.geometry("1180x760")
        self.minsize(900, 600)
        self.configure(fg_color=WARNA_LATAR)

        self.teks_output_terakhir = ""   # disimpan untuk fitur unduh
        self.judul_program_terakhir = ""

        self._bangun_tampilan()

    # ── Membangun seluruh tampilan jendela ─────────────────────────────────────

    def _bangun_tampilan(self):
        # Grid utama: kiri (panel kontrol) | kanan (output)
        self.grid_columnconfigure(0, weight=0)
        self.grid_columnconfigure(1, weight=1)
        self.grid_rowconfigure(0, weight=1)

        self._bangun_panel_kiri()
        self._bangun_panel_kanan()

    # ── PANEL KIRI: judul, pilihan menu, editor kode, tombol jalankan ─────────

    def _bangun_panel_kiri(self):
        panel = ctk.CTkFrame(self, fg_color=WARNA_PANEL, corner_radius=0, width=420)
        panel.grid(row=0, column=0, sticky="nsew")
        panel.grid_propagate(False)
        panel.grid_columnconfigure(0, weight=1)
        panel.grid_rowconfigure(4, weight=1)

        # Header / judul aplikasi
        header = ctk.CTkFrame(panel, fg_color="transparent")
        header.grid(row=0, column=0, sticky="ew", padx=20, pady=(20, 10))
        ctk.CTkLabel(
            header, text="🇮🇩 KOMPILER NUSANTARA",
            font=FONT_JUDUL, text_color=WARNA_AKSEN, anchor="w"
        ).pack(anchor="w")
        ctk.CTkLabel(
            header, text="Aplikasi Desktop — v4.0",
            font=FONT_SUBJUDUL, text_color=WARNA_TEKS_REDUP, anchor="w"
        ).pack(anchor="w")

        # Pilihan menu contoh
        ctk.CTkLabel(
            panel, text="PILIH PROGRAM CONTOH",
            font=FONT_LABEL, text_color=WARNA_TEKS, anchor="w"
        ).grid(row=1, column=0, sticky="ew", padx=20, pady=(10, 4))

        daftar_menu = ["0 — Tulis kode sendiri"] + [
            f"{k} — {v['judul']}" for k, v in kompiler_core.CONTOH.items()
        ]
        self.combo_menu = ctk.CTkComboBox(
            panel, values=daftar_menu, font=FONT_SUBJUDUL,
            dropdown_font=FONT_SUBJUDUL, command=self._saat_menu_dipilih,
            fg_color=WARNA_LATAR, button_color=WARNA_AKSEN,
            button_hover_color=WARNA_AKSEN_HOVER, border_color=WARNA_AKSEN,
        )
        self.combo_menu.set("0 — Tulis kode sendiri")
        self.combo_menu.grid(row=2, column=0, sticky="ew", padx=20, pady=(0, 10))

        # Editor kode sumber
        ctk.CTkLabel(
            panel, text="KODE SUMBER (.nusa)",
            font=FONT_LABEL, text_color=WARNA_TEKS, anchor="w"
        ).grid(row=3, column=0, sticky="ew", padx=20, pady=(6, 4))

        self.kotak_kode = ctk.CTkTextbox(
            panel, font=FONT_KODE, fg_color="#0f0f1a", text_color="#7ee787",
            corner_radius=8, border_width=1, border_color="#3a3a5a", wrap="none"
        )
        self.kotak_kode.grid(row=4, column=0, sticky="nsew", padx=20, pady=(0, 14))

        # Tombol-tombol aksi
        bingkai_tombol = ctk.CTkFrame(panel, fg_color="transparent")
        bingkai_tombol.grid(row=5, column=0, sticky="ew", padx=20, pady=(0, 20))
        bingkai_tombol.grid_columnconfigure((0, 1), weight=1)

        self.tombol_jalankan = ctk.CTkButton(
            bingkai_tombol, text="▶  JALANKAN KOMPILASI", font=FONT_TOMBOL,
            fg_color=WARNA_AKSEN, hover_color=WARNA_AKSEN_HOVER, text_color="#1a1a2e",
            height=42, corner_radius=8, command=self._jalankan_kompilasi
        )
        self.tombol_jalankan.grid(row=0, column=0, columnspan=2, sticky="ew", pady=(0, 8))

        self.tombol_unduh = ctk.CTkButton(
            bingkai_tombol, text="⬇  Unduh Hasil (.txt)", font=FONT_SUBJUDUL,
            fg_color="#2d2d44", hover_color="#3a3a5a", text_color=WARNA_TEKS,
            height=36, corner_radius=8, command=self._unduh_hasil
        )
        self.tombol_unduh.grid(row=1, column=0, sticky="ew", padx=(0, 5))

        self.tombol_bersihkan = ctk.CTkButton(
            bingkai_tombol, text="🗑  Bersihkan", font=FONT_SUBJUDUL,
            fg_color="#2d2d44", hover_color="#3a3a5a", text_color=WARNA_TEKS,
            height=36, corner_radius=8, command=self._bersihkan_semua
        )
        self.tombol_bersihkan.grid(row=1, column=1, sticky="ew", padx=(5, 0))

        # Muat contoh pertama secara default
        self._saat_menu_dipilih("0 — Tulis kode sendiri")

    # ── PANEL KANAN: status pipeline + area output ─────────────────────────────

    def _bangun_panel_kanan(self):
        panel = ctk.CTkFrame(self, fg_color=WARNA_LATAR, corner_radius=0)
        panel.grid(row=0, column=1, sticky="nsew")
        panel.grid_columnconfigure(0, weight=1)
        panel.grid_rowconfigure(2, weight=1)

        # Header kanan
        header = ctk.CTkFrame(panel, fg_color="transparent")
        header.grid(row=0, column=0, sticky="ew", padx=20, pady=(20, 6))
        ctk.CTkLabel(
            header, text="HASIL KOMPILASI",
            font=FONT_JUDUL, text_color=WARNA_TEKS, anchor="w"
        ).pack(anchor="w")

        # Baris status (indikator ringkas)
        self.bingkai_status = ctk.CTkFrame(panel, fg_color=WARNA_PANEL, corner_radius=8, height=46)
        self.bingkai_status.grid(row=1, column=0, sticky="ew", padx=20, pady=(0, 10))
        self.label_status = ctk.CTkLabel(
            self.bingkai_status, text="  Siap. Pilih program lalu klik JALANKAN KOMPILASI.",
            font=FONT_SUBJUDUL, text_color=WARNA_TEKS_REDUP, anchor="w"
        )
        self.label_status.pack(anchor="w", padx=14, pady=10)

        # Area output (scrollable textbox)
        self.kotak_output = ctk.CTkTextbox(
            panel, font=FONT_OUTPUT, fg_color="#0d0d17", text_color=WARNA_TEKS,
            corner_radius=8, border_width=1, border_color="#3a3a5a"
        )
        self.kotak_output.grid(row=2, column=0, sticky="nsew", padx=20, pady=(0, 20))
        self._atur_tag_warna()
        self.kotak_output.insert(
            "1.0",
            "Selamat datang di Kompiler Nusantara!\n\n"
            "Pilih salah satu program contoh di panel kiri, atau pilih "
            "'0 — Tulis kode sendiri' untuk menulis program Bahasa Nusantara "
            "Anda sendiri, lalu klik tombol JALANKAN KOMPILASI."
        )
        self.kotak_output.configure(state="disabled")

    def _atur_tag_warna(self):
        """Definisikan tag warna pada textbox output untuk highlight sederhana."""
        self.kotak_output.tag_config("judul", foreground=WARNA_AKSEN)
        self.kotak_output.tag_config("sukses", foreground=WARNA_HIJAU)
        self.kotak_output.tag_config("galat", foreground=WARNA_MERAH)
        self.kotak_output.tag_config("info", foreground=WARNA_BIRU)
        self.kotak_output.tag_config("biasa", foreground=WARNA_TEKS)

    # ── Event handlers ──────────────────────────────────────────────────────────

    def _saat_menu_dipilih(self, nilai_terpilih: str):
        kode_menu = nilai_terpilih.split(" — ")[0].strip()
        self.kotak_kode.delete("1.0", "end")
        if kode_menu == "0":
            self.kotak_kode.insert(
                "1.0",
                "// Tulis kode Bahasa Nusantara Anda di sini\n"
                "BUAT x SAMA_DENGAN 10\n"
                "BUAT y SAMA_DENGAN 5\n"
                "TAMPIL x TAMBAH y\n"
            )
        elif kode_menu in kompiler_core.CONTOH:
            self.kotak_kode.insert("1.0", kompiler_core.CONTOH[kode_menu]["kode"])

    def _bersihkan_semua(self):
        self.kotak_kode.delete("1.0", "end")
        self.kotak_output.configure(state="normal")
        self.kotak_output.delete("1.0", "end")
        self.kotak_output.configure(state="disabled")
        self.label_status.configure(text="  Dibersihkan. Siap untuk kompilasi baru.")
        self.teks_output_terakhir = ""

    def _jalankan_kompilasi(self):
        kode_sumber = self.kotak_kode.get("1.0", "end").rstrip("\n")
        if not kode_sumber.strip():
            messagebox.showwarning("Kode Kosong", "Silakan tulis atau pilih kode terlebih dahulu.")
            return

        nilai_menu = self.combo_menu.get().split(" — ")[0].strip()
        lewati_eksekusi = False
        if nilai_menu in kompiler_core.CONTOH:
            lewati_eksekusi = kompiler_core.CONTOH[nilai_menu].get("lewati_eksekusi", False)
            self.judul_program_terakhir = kompiler_core.CONTOH[nilai_menu]["judul"]
        else:
            self.judul_program_terakhir = "Kode Tulisan Sendiri"

        self.label_status.configure(text="  ⏳ Mengompilasi... mohon tunggu.")
        self.update_idletasks()

        # Tangkap seluruh print() dari logic compiler ASLI (main.py) tanpa
        # mengubahnya sedikit pun — redirect stdout ke buffer di memori.
        buffer = io.StringIO()
        try:
            with contextlib.redirect_stdout(buffer):
                hasil_sukses = kompiler_core.kompilasi(
                    kode_sumber, verbose=True, lewati_eksekusi=lewati_eksekusi
                )
        except Exception as e:
            hasil_sukses = False
            buffer.write(f"\n[GALAT TAK TERDUGA DI APLIKASI]: {e}\n")

        teks_mentah = buffer.getvalue()
        teks_bersih = bersihkan_kode_ansi(teks_mentah)
        self.teks_output_terakhir = teks_bersih

        self._tampilkan_output(teks_bersih)

        if hasil_sukses:
            self.label_status.configure(text="  ✔  Kompilasi berhasil.", text_color=WARNA_HIJAU)
        else:
            self.label_status.configure(text="  ✘  Kompilasi dihentikan (lihat detail di bawah).", text_color=WARNA_MERAH)

    def _tampilkan_output(self, teks: str):
        self.kotak_output.configure(state="normal")
        self.kotak_output.delete("1.0", "end")

        for baris in teks.splitlines():
            tag = "biasa"
            if baris.strip().startswith(("┌", "└", "│")) or "KOMPILER NUSANTARA" in baris or "HASIL AKHIR" in baris:
                tag = "judul"
            elif "✔" in baris:
                tag = "sukses"
            elif "✘" in baris or "GALAT" in baris:
                tag = "galat"
            elif "ℹ" in baris or baris.strip().startswith("▶"):
                tag = "info"
            self.kotak_output.insert("end", baris + "\n", tag)

        self.kotak_output.configure(state="disabled")
        self.kotak_output.see("1.0")

    def _unduh_hasil(self):
        if not self.teks_output_terakhir.strip():
            messagebox.showinfo("Belum Ada Hasil", "Jalankan kompilasi terlebih dahulu sebelum mengunduh.")
            return

        nama_default = f"hasil_kompilasi_{datetime.now().strftime('%Y%m%d_%H%M%S')}.txt"
        path_simpan = filedialog.asksaveasfilename(
            initialfile=nama_default,
            defaultextension=".txt",
            filetypes=[("File Teks", "*.txt"), ("Semua File", "*.*")],
            title="Simpan Hasil Kompilasi Sebagai"
        )
        if not path_simpan:
            return

        try:
            with open(path_simpan, "w", encoding="utf-8") as f:
                f.write(f"HASIL KOMPILASI — KOMPILER NUSANTARA\n")
                f.write(f"Program  : {self.judul_program_terakhir}\n")
                f.write(f"Waktu    : {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n")
                f.write("=" * 64 + "\n\n")
                f.write(self.teks_output_terakhir)
            messagebox.showinfo("Berhasil Disimpan", f"Hasil kompilasi berhasil disimpan ke:\n{path_simpan}")
        except Exception as e:
            messagebox.showerror("Gagal Menyimpan", f"Terjadi kesalahan saat menyimpan file:\n{e}")


def main():
    app = AplikasiKompilerNusantara()
    app.mainloop()


if __name__ == "__main__":
    main()
