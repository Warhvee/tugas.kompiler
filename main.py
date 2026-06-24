"""
╔══════════════════════════════════════════════════════════════════╗
║        KOMPILER NUSANTARA  v4.0 — Revisi Tahap 1 + Tahap 2      ║
║  Bahasa Masukan  → Bahasa Nusantara (sintaks Indonesia)          ║
║  Pipeline Lengkap sesuai Diagram Compiler:                       ║
║    [1] Analisis Leksikal    → Token (baris + kolom)              ║
║    [2] Analisis Sintaksis   → AST                                ║
║    [3] Analisis Semantik    → Validasi Tipe, Scope, Multi-Error  ║
║        Tabel Simbol (dengan scope) & Penangan Galat (profesional)║
║        Sistem Peringatan (unused var, infinite loop, dll)        ║
║    [4] Kode Antara          → TAC + Loop Unrolling               ║
║    [5] Pengoptimal Kode     → Strength Reduction + Folding +     ║
║                                Propagasi Agresif + Dead Code     ║
║        Basic Block & Control Flow Graph (CFG)                    ║
║        Alokasi Register (Linear Scan)                            ║
║    [6] Kode Akhir           → Assembly Nusantara + Eksekusi      ║
╚══════════════════════════════════════════════════════════════════╝
"""

import sys, os
sys.path.insert(0, os.path.dirname(__file__))

from analis_leksikal        import AnalisLeksikal
from analis_sintaksis       import AnalisSintaksis
from analis_semantik        import AnalisSemanTik
from tabel_simbol           import TabelSimbol
from penangan_galat         import GalatKompiler, PenanganGalat
from pembangkit_kode_antara import PembangkitKodeAntara
from pengoptimal_kode       import PengoptimalKode
from pembangkit_kode_akhir  import PembangkitKodeAkhir
from sistem_peringatan      import PemeriksaPeringatan
from graf_alir_kontrol      import GrafAlirKontrol
from alokasi_register       import AlokasiRegister

# ── Warna terminal ─────────────────────────────────────────────────────────────
RESET  = "\033[0m";  BOLD   = "\033[1m"
KUNING = "\033[93m"; CYAN   = "\033[96m"
HIJAU  = "\033[92m"; MERAH  = "\033[91m"
UNGU   = "\033[95m"; BIRU   = "\033[94m"
DIM    = "\033[2m";  PUTIH  = "\033[97m"

def judul(teks, warna=CYAN):
    garis = "─" * 60
    print(f"\n{warna}{BOLD}┌{garis}┐{RESET}")
    print(f"{warna}{BOLD}│  {teks:<58}│{RESET}")
    print(f"{warna}{BOLD}└{garis}┘{RESET}")

def bagian(teks, warna=CYAN):
    print(f"\n{warna}{BOLD}▶ {teks}{RESET}")
    print(f"{DIM}{'─'*55}{RESET}")

def ok(teks):    print(f"{HIJAU}  ✔  {teks}{RESET}")
def galat(teks): print(f"{MERAH}  ✘  {teks}{RESET}")
def info(teks):  print(f"{BIRU}  ℹ  {teks}{RESET}")


def cetak_galat_lengkap(g: GalatKompiler):
    """Tampilkan galat dengan cuplikan baris dan pointer '^' jika tersedia."""
    for baris_teks in g.laporan_lengkap().splitlines():
        if baris_teks.strip().startswith('^'):
            print(f"  {KUNING}{baris_teks}{RESET}")
        elif baris_teks.strip().startswith(('1.', '2.', '3.', '4.')):
            print(f"  {BIRU}{baris_teks}{RESET}")
        elif baris_teks.strip() == 'Saran perbaikan:':
            print(f"  {CYAN}{BOLD}{baris_teks}{RESET}")
        elif baris_teks.startswith('[GALAT'):
            print(f"  {MERAH}{BOLD}{baris_teks}{RESET}")
        else:
            print(f"  {DIM}{baris_teks}{RESET}")


# ── Pipeline Kompiler Utama ────────────────────────────────────────────────────

def kompilasi(kode_sumber: str, verbose: bool = True, lewati_eksekusi: bool = False) -> bool:
    judul("KOMPILER NUSANTARA  —  Pipeline Lengkap", KUNING)
    print(f"\n{DIM}Kode sumber yang dikompilasi:{RESET}")
    for i, baris in enumerate(kode_sumber.strip().splitlines(), 1):
        print(f"  {DIM}{i:>3} │{RESET}  {baris}")

    daftar_baris   = kode_sumber.splitlines()
    penangan_galat = PenanganGalat()
    tabel_simbol   = TabelSimbol()

    # ── FASE 1 — ANALISIS LEKSIKAL ─────────────────────────────────────────────
    bagian("FASE 1 — ANALISIS LEKSIKAL (Lexical Analysis)")
    try:
        analis = AnalisLeksikal(kode_sumber)
        token  = analis.analisis()
        ok(f"Tokenisasi berhasil: {len(token)} token ditemukan")
        if verbose:
            for tok in token:
                print(f"    {UNGU}{tok.jenis:<15}{RESET} {repr(tok.nilai):<15} "
                      f"{DIM}(baris {tok.baris}, kolom {tok.kolom}){RESET}")
    except GalatKompiler as e:
        cetak_galat_lengkap(e)
        print(f"\n{MERAH}  Kompilasi berhenti di Fase 1.{RESET}")
        return False

    # ── FASE 2 — ANALISIS SINTAKSIS ────────────────────────────────────────────
    bagian("FASE 2 — ANALISIS SINTAKSIS (Syntax Analysis → AST)")
    try:
        parser = AnalisSintaksis(token, daftar_baris)
        ast    = parser.urai()
        ok(f"Pohon Sintaks Abstrak (AST) berhasil: {len(ast.isi)} pernyataan")
    except GalatKompiler as e:
        print()
        cetak_galat_lengkap(e)
        print(f"\n{MERAH}  Kompilasi berhenti di Fase 2.{RESET}")
        return False

    # ── FASE 3 — ANALISIS SEMANTIK ─────────────────────────────────────────────
    bagian("FASE 3 — ANALISIS SEMANTIK (Semantic Analysis)")
    semantik = AnalisSemanTik(tabel_simbol, penangan_galat, daftar_baris)
    semantik.periksa(ast)

    if penangan_galat.ada_galat():
        jumlah = penangan_galat.jumlah_galat()
        teks_judul = f"{jumlah} GALAT SEMANTIK TERDETEKSI"
        print(f"\n{MERAH}{BOLD}  ╔══════════════════════════════════════════════════╗{RESET}")
        print(f"{MERAH}{BOLD}  ║   {teks_judul:<48}║{RESET}")
        print(f"{MERAH}{BOLD}  ╚══════════════════════════════════════════════════╝{RESET}")
        for i, g in enumerate(penangan_galat.daftar_galat, 1):
            print(f"\n{BOLD}  ── Galat #{i} ──{RESET}")
            cetak_galat_lengkap(g)
        print(f"\n{KUNING}  Penangan Galat menghentikan kompilasi di Fase 3.{RESET}")
        print(f"{KUNING}  Total {penangan_galat.jumlah_galat()} galat ditemukan. "
              f"Semua galat dilaporkan sekaligus (Multiple Error Detection).{RESET}\n")
        return False
    else:
        ok("Pemeriksaan semantik lulus — tidak ada galat tipe, scope, atau variabel")

    # ── SISTEM PERINGATAN (Warning System) ─────────────────────────────────────
    bagian("SISTEM PERINGATAN (Warning System)", KUNING)
    pemeriksa_peringatan = PemeriksaPeringatan()
    daftar_peringatan = pemeriksa_peringatan.periksa(ast)
    if daftar_peringatan:
        for p in daftar_peringatan:
            print(f"  {KUNING}⚠  {p}{RESET}")
    else:
        ok("Tidak ada peringatan — kode bersih dari potensi masalah umum")

    # ── TABEL SIMBOL ───────────────────────────────────────────────────────────
    bagian("TABEL SIMBOL (Symbol Table) — dengan Informasi Scope", UNGU)
    info("Kolom 'Scope' menunjukkan lingkup blok tempat variabel dideklarasikan.")
    info("Kolom 'Alamat' adalah alamat memori virtual (offset) milik variabel.")
    print(tabel_simbol.tampilkan())

    # ── FASE 4 — PEMBANGKIT KODE ANTARA ────────────────────────────────────────
    bagian("FASE 4 — PEMBANGKIT KODE ANTARA (Intermediate Code — Three-Address Code)")
    pka = PembangkitKodeAntara()
    instruksi = pka.bangkit(ast)
    ok(f"Three-Address Code (KTA) berhasil: {len(instruksi)} instruksi")
    laporan_unroll = pka.laporan_unroll()
    if laporan_unroll:
        for baris in laporan_unroll.splitlines():
            print(f"  {HIJAU}{baris}{RESET}")
    print(f"\n{DIM}Kode Tiga Alamat (KTA) sebelum optimasi:{RESET}")
    print(pka.cetak_kta())

    # ── FASE 5 — PENGOPTIMAL KODE ──────────────────────────────────────────────
    bagian("FASE 5 — PENGOPTIMAL KODE (Code Optimization — Agresif)")
    opt = PengoptimalKode(instruksi)
    instruksi_opt = opt.optimalkan()
    ok("Optimasi multi-pass selesai (folding + propagasi + eliminasi kode mati)")
    print(f"\n{DIM}Laporan Optimasi:{RESET}")
    for baris in opt.laporan_optimasi().splitlines():
        if baris.startswith(('[Pelipatan', '[Propagasi', '[Kode Mati', '[Eliminasi', '[Reduksi')):
            print(f"  {HIJAU}{baris}{RESET}")
        else:
            print(f"  {DIM}{baris}{RESET}")
    if verbose:
        print(f"\n{DIM}KTA SETELAH optimasi:{RESET}")
        print(opt.cetak_kta())

    # ── ANALISIS BASIC BLOCK & CONTROL FLOW GRAPH ──────────────────────────────
    bagian("ANALISIS BASIC BLOCK & CONTROL FLOW GRAPH (CFG)", UNGU)
    cfg = GrafAlirKontrol(instruksi_opt)
    cfg.bangun()
    ok(f"Kode dipecah menjadi {len(cfg.blok)} Basic Block")
    if verbose:
        print(f"\n{DIM}{cfg.cetak_cfg()}{RESET}")
    loop_terdeteksi = cfg.deteksi_loop()
    if loop_terdeteksi:
        info(f"Struktur loop terdeteksi via back-edge: {loop_terdeteksi}")

    # ── ALOKASI REGISTER (Linear Scan) ─────────────────────────────────────────
    bagian("ALOKASI REGISTER (Register Allocation — Linear Scan)", UNGU)
    alokasi = AlokasiRegister(instruksi_opt, jumlah_register=4)
    peta_register = alokasi.alokasikan()
    ok("Alokasi register selesai")
    if verbose:
        print(f"\n{DIM}{alokasi.laporan()}{RESET}")

    # ── FASE 6 — PEMBANGKIT KODE AKHIR ─────────────────────────────────────────
    bagian("FASE 6 — PEMBANGKIT KODE AKHIR (Code Generation → Assembly Nusantara)")
    pka_akhir = PembangkitKodeAkhir(instruksi_opt, tabel_simbol, peta_register)
    kode_asm  = pka_akhir.bangkit_kode_nusantara()
    ok("Assembly Nusantara (instruksi mesin virtual) berhasil dibangkitkan")
    ok("Register pada Assembly kini hasil Linear Scan — dipakai ulang secara efisien")
    if verbose:
        print(f"\n{DIM}{kode_asm}{RESET}")

    # ── EKSEKUSI MESIN VIRTUAL ─────────────────────────────────────────────────
    if lewati_eksekusi:
        judul("EKSEKUSI DILEWATI (Demo Peringatan Saja)", KUNING)
        print(f"  {KUNING}Program ini memuat potensi infinite loop yang sudah dideteksi")
        print(f"  oleh Sistem Peringatan di atas. Eksekusi sengaja TIDAK dijalankan")
        print(f"  penuh agar terminal tidak macet — cukup untuk menunjukkan bahwa")
        print(f"  Sistem Peringatan berhasil mendeteksi masalah ini SEBELUM")
        print(f"  program benar-benar dijalankan.{RESET}\n")
        print(f"{HIJAU}{BOLD}  ✔  Kompilasi Nusantara selesai (eksekusi dilewati sesuai permintaan).{RESET}\n")
        return True

    output, galat_jalan = pka_akhir.jalankan()

    bagian("TABEL SIMBOL SETELAH EKSEKUSI (Nilai Terupdate)", UNGU)
    print(tabel_simbol.tampilkan())

    # ── HASIL AKHIR ────────────────────────────────────────────────────────────
    judul("HASIL AKHIR — OUTPUT PROGRAM (Mesin Virtual Nusantara)", HIJAU)
    if output:
        for baris in output.splitlines():
            print(f"  {HIJAU}{BOLD}{baris}{RESET}")
    else:
        info("(tidak ada perintah TAMPIL dalam program)")

    if galat_jalan:
        print(f"\n  {MERAH}{BOLD}{galat_jalan}{RESET}\n")
        return False

    print(f"\n{HIJAU}{BOLD}  ✔  Kompilasi Nusantara selesai dengan sukses!{RESET}\n")
    return True


# ── Program-program contoh ─────────────────────────────────────────────────────

CONTOH = {
    "1": {
        "judul": "Hitung Aritmetika Dasar",
        "kode": """\
BUAT panjang SAMA_DENGAN 10
BUAT lebar SAMA_DENGAN 5
BUAT luas SAMA_DENGAN panjang KALI lebar
BUAT keliling SAMA_DENGAN 2 KALI (panjang TAMBAH lebar)
TAMPIL luas
TAMPIL keliling
"""
    },
    "2": {
        "judul": "Percabangan JIKA / JIKA_TIDAK",
        "kode": """\
BUAT nilai SAMA_DENGAN 78
JIKA (nilai LEBIH_SAMA 75) MAKA {
    TAMPIL "Selamat, kamu LULUS!"
} JIKA_TIDAK {
    TAMPIL "Maaf, kamu TIDAK LULUS."
}
"""
    },
    "3": {
        "judul": "Perulangan SELAMA",
        "kode": """\
BUAT hitungan SAMA_DENGAN 1
SELAMA (hitungan KURANG_SAMA 5) LAKUKAN {
    TAMPIL hitungan
    UBAH hitungan JADI hitungan TAMBAH 1
}
TAMPIL "Selesai menghitung!"
"""
    },
    "4": {
        "judul": "Menghitung Faktorial (5!)",
        "kode": """\
BUAT angka SAMA_DENGAN 5
BUAT hasil SAMA_DENGAN 1
BUAT pencacah SAMA_DENGAN 1
SELAMA (pencacah KURANG_SAMA angka) LAKUKAN {
    UBAH hasil JADI hasil KALI pencacah
    UBAH pencacah JADI pencacah TAMBAH 1
}
TAMPIL "Faktorial 5 adalah:"
TAMPIL hasil
"""
    },
    "5": {
        "judul": "Demo Propagasi Konstanta Agresif (Sesuai Contoh Dosen)",
        "kode": """\
// Demo: x, y, dan hasil semuanya konstan -> harus runtut jadi 1 instruksi
BUAT x SAMA_DENGAN 100
BUAT y SAMA_DENGAN 3 KALI 7
BUAT hasil SAMA_DENGAN x KURANG y
TAMPIL hasil
"""
    },
    "6": {
        "judul": "Demo Galat Semantik A: Teks + Angka",
        "kode": """\
// Skenario A: Menjumlahkan teks dengan angka — harus GALAT
BUAT x SAMA_DENGAN "Nusantara"
BUAT y SAMA_DENGAN 10
BUAT hasil SAMA_DENGAN x TAMBAH y
"""
    },
    "7": {
        "judul": "Demo Galat Semantik B: Variabel Belum Dideklarasikan",
        "kode": """\
// Skenario B: Mengubah variabel yang belum dibuat — harus GALAT
UBAH nilai JADI 100
"""
    },
    "8": {
        "judul": "Demo Multiple Error Detection (3 Galat Sekaligus)",
        "kode": """\
BUAT x SAMA_DENGAN 10
UBAH y JADI 5
BUAT teks SAMA_DENGAN "halo"
BUAT z SAMA_DENGAN teks TAMBAH x
BUAT x SAMA_DENGAN 99
"""
    },
    "9": {
        "judul": "Demo Scope: Variabel di Blok JIKA Tidak Bisa Diakses di Luar",
        "kode": """\
BUAT a SAMA_DENGAN 5
JIKA (a LEBIH_DARI 0) MAKA {
    BUAT b SAMA_DENGAN 10
    TAMPIL b
}
TAMPIL b
"""
    },
    "10": {
        "judul": "Demo Strength Reduction (x KALI 1, x TAMBAH 0, x KALI 0)",
        "kode": """\
BUAT a SAMA_DENGAN 25
BUAT b SAMA_DENGAN a KALI 1
BUAT c SAMA_DENGAN a TAMBAH 0
BUAT d SAMA_DENGAN a KALI 0
TAMPIL b
TAMPIL c
TAMPIL d
"""
    },
    "11": {
        "judul": "Demo Loop Unrolling (loop kecil dibongkar otomatis)",
        "kode": """\
BUAT hitungan SAMA_DENGAN 1
SELAMA (hitungan KURANG_SAMA 5) LAKUKAN {
    TAMPIL hitungan
    UBAH hitungan JADI hitungan TAMBAH 1
}
TAMPIL "Selesai!"
"""
    },
    "12": {
        "judul": "Demo Warning System (variabel tak terpakai, kondisi statis)",
        "kode": """\
BUAT x SAMA_DENGAN 10
BUAT y SAMA_DENGAN 20
JIKA (5 LEBIH_DARI 3) MAKA {
    TAMPIL "selalu jalan"
}
TAMPIL x
"""
    },
    "13": {
        "judul": "Demo Warning: Potensi Pembagian dengan Nol",
        "kode": """\
BUAT a SAMA_DENGAN 10
BUAT b SAMA_DENGAN a BAGI 0
TAMPIL b
"""
    },
    "14": {
        "judul": "Demo Warning: Potensi Infinite Loop (TIDAK dieksekusi penuh)",
        "kode": """\
BUAT i SAMA_DENGAN 0
SELAMA (i KURANG_DARI 10) LAKUKAN {
    TAMPIL "halo"
}
""",
        "lewati_eksekusi": True
    },
}


def menu_interaktif():
    print(f"\n{KUNING}{BOLD}╔══════════════════════════════════════════════╗")
    print(f"║   KOMPILER NUSANTARA v4.0 — MENU UTAMA       ║")
    print(f"╚══════════════════════════════════════════════╝{RESET}")
    print(f"\nPilih program contoh atau tulis kode sendiri:\n")
    for k, v in CONTOH.items():
        ikon = ""
        if "Galat" in v["judul"]:
            ikon = f"{MERAH}[GALAT]{RESET}"
        elif "Scope" in v["judul"]:
            ikon = f"{MERAH}[GALAT]{RESET}"
        elif "Warning" in v["judul"]:
            ikon = f"{KUNING}[PERINGATAN]{RESET}"
        print(f"  {CYAN}[{k}]{RESET} {v['judul']} {ikon}")
    print(f"  {CYAN}[0]{RESET} Tulis kode sendiri")
    print(f"  {CYAN}[k]{RESET} Keluar\n")

    pilihan = input(f"{BOLD}Pilihan Anda: {RESET}").strip()

    if pilihan == 'k':
        print("Sampai jumpa!"); return

    lewati_eksekusi = False
    if pilihan in CONTOH:
        kode = CONTOH[pilihan]["kode"]
        lewati_eksekusi = CONTOH[pilihan].get("lewati_eksekusi", False)
        print(f"\n{DIM}Program: {CONTOH[pilihan]['judul']}{RESET}")
    elif pilihan == '0':
        print(f"\n{DIM}Ketik kode Nusantara Anda.")
        print(f"Ketik {KUNING}SELESAI{RESET}{DIM} di baris baru untuk mulai mengompilasi.{RESET}")
        print(f"{DIM}{'─'*50}{RESET}")
        baris_list = []
        while True:
            baris = input()
            if baris.strip() == 'SELESAI':
                break
            baris_list.append(baris)
        kode = "\n".join(baris_list)
        if not kode.strip():
            print(f"{KUNING}Tidak ada kode yang dimasukkan.{RESET}")
            return
    else:
        print(f"{MERAH}Pilihan tidak valid.{RESET}"); return

    kompilasi(kode, lewati_eksekusi=lewati_eksekusi)


# ── Titik masuk program ────────────────────────────────────────────────────────

if __name__ == "__main__":
    if len(sys.argv) > 1:
        filepath = sys.argv[1]
        try:
            with open(filepath, 'r', encoding='utf-8') as f:
                kode = f.read()
            kompilasi(kode)
        except FileNotFoundError:
            print(f"{MERAH}File tidak ditemukan: {filepath}{RESET}")
    else:
        while True:
            menu_interaktif()
            print()
            lagi = input(f"{DIM}Coba program lain? (y/t): {RESET}").strip().lower()
            if lagi != 'y':
                break
