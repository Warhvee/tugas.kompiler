"""
FASE 1 — ANALISIS LEKSIKAL (Lexical Analysis)
Memecah kode sumber bahasa Nusantara menjadi Token.

Setiap Token kini menyimpan baris DAN kolom — informasi ini diteruskan
ke semua fase berikutnya agar Penangan Galat bisa menunjukkan lokasi
error secara presisi dengan pointer '^', sesuai standar compiler profesional.

Kata kunci bahasa Nusantara:
  BUAT          → deklarasi variabel
  SAMA_DENGAN   → assignment / nilai awal
  UBAH          → ubah nilai variabel
  JADI          → assignment untuk UBAH
  JIKA          → if
  MAKA          → then (setelah kondisi)
  JIKA_TIDAK    → else
  SELAMA        → while
  LAKUKAN       → do (setelah kondisi while)
  TAMPIL        → print
  DAN           → and
  ATAU          → or
  TIDAK         → not / negasi
  LEBIH_DARI    → >
  KURANG_DARI   → <
  SAMA          → ==
  TIDAK_SAMA    → !=
  LEBIH_SAMA    → >=
  KURANG_SAMA   → <=
  BENAR         → true
  SALAH         → false
"""

import re
from penangan_galat import GalatKompiler

# ── Definisi pola token ───────────────────────────────────────────────────────

POLA_TOKEN = [
    # Nilai literal
    ('ANGKA',        r'\d+(\.\d+)?'),
    ('TEKS',         r'"[^"]*"'),
    # Komentar — harus sebelum BAGI agar // tidak terbaca sebagai dua /
    ('KOMENTAR',     r'//[^\n]*'),
    ('LEBIH_SAMA',   r'\bLEBIH_SAMA\b'),
    ('KURANG_SAMA',  r'\bKURANG_SAMA\b'),
    ('TIDAK_SAMA',   r'\bTIDAK_SAMA\b'),
    ('SAMA_DENGAN',  r'\bSAMA_DENGAN\b'),
    ('LEBIH_DARI',   r'\bLEBIH_DARI\b'),
    ('KURANG_DARI',  r'\bKURANG_DARI\b'),
    ('JIKA_TIDAK',   r'\bJIKA_TIDAK\b'),
    ('BUAT',         r'\bBUAT\b'),
    ('UBAH',         r'\bUBAH\b'),
    ('JADI',         r'\bJADI\b'),
    ('JIKA',         r'\bJIKA\b'),
    ('MAKA',         r'\bMAKA\b'),
    ('SELAMA',       r'\bSELAMA\b'),
    ('LAKUKAN',      r'\bLAKUKAN\b'),
    ('TAMPIL',       r'\bTAMPIL\b'),
    ('DAN',          r'\bDAN\b'),
    ('ATAU',         r'\bATAU\b'),
    ('TIDAK',        r'\bTIDAK\b'),
    ('SAMA',         r'\bSAMA\b'),
    ('BENAR',        r'\bBENAR\b'),
    ('SALAH',        r'\bSALAH\b'),
    # Operator aritmetika dalam kata
    ('KALI',         r'\bKALI\b'),
    ('BAGI',         r'\bBAGI\b'),
    ('TAMBAH',       r'\bTAMBAH\b'),
    ('KURANG',       r'\bKURANG\b'),
    # Identifier (nama variabel)
    ('NAMA',         r'[a-zA-Z_][a-zA-Z0-9_]*'),
    # Tanda baca
    ('BUKA',         r'\('),
    ('TUTUP',        r'\)'),
    ('BUKA_BLOK',    r'\{'),
    ('TUTUP_BLOK',   r'\}'),
    # Abaikan
    ('BARIS_BARU',   r'\n'),
    ('SPASI',        r'[ \t]+'),
]


class Token:
    def __init__(self, jenis: str, nilai, baris: int, kolom: int):
        self.jenis = jenis
        self.nilai = nilai
        self.baris = baris
        self.kolom = kolom   # posisi kolom (mulai dari 1) di baris tersebut

    def __repr__(self):
        return f"Token({self.jenis}, {self.nilai!r}, baris={self.baris}, kolom={self.kolom})"


class AnalisLeksikal:
    """FASE 1 — Analisis Leksikal"""

    def __init__(self, kode_sumber: str):
        self.kode   = kode_sumber
        self.token  = []
        # Simpan daftar baris asli untuk ditampilkan ulang oleh Error Handler
        self.daftar_baris = kode_sumber.splitlines() if kode_sumber else ['']

    def analisis(self) -> list[Token]:
        pola_gabung = '|'.join(f'(?P<{nama}>{pola})' for nama, pola in POLA_TOKEN)
        regex     = re.compile(pola_gabung)
        baris     = 1
        awal_baris = 0   # indeks karakter tempat baris saat ini dimulai

        for mo in regex.finditer(self.kode):
            jenis = mo.lastgroup
            nilai = mo.group()
            kolom = mo.start() - awal_baris + 1   # kolom dihitung dari 1

            if jenis == 'BARIS_BARU':
                baris += 1
                awal_baris = mo.end()
                continue
            elif jenis in ('SPASI', 'KOMENTAR'):
                continue
            elif jenis == 'ANGKA':
                nilai = float(nilai) if '.' in str(nilai) else int(nilai)
            elif jenis == 'TEKS':
                nilai = nilai[1:-1]   # hapus tanda kutip
            elif jenis == 'BENAR':
                nilai = True
            elif jenis == 'SALAH':
                nilai = False

            self.token.append(Token(jenis, nilai, baris, kolom))

        return self.token

    def ambil_baris(self, nomor_baris: int) -> str:
        """Kembalikan teks baris ke-N dari kode sumber (untuk Error Handler)."""
        if 1 <= nomor_baris <= len(self.daftar_baris):
            return self.daftar_baris[nomor_baris - 1]
        return ""
