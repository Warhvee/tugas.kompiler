"""
SISTEM PERINGATAN (Warning System)

Berbeda dengan Galat (Error) yang menghentikan kompilasi, Peringatan
(Warning) hanya memberi tahu potensi masalah tanpa menghentikan proses.
Compiler profesional seperti GCC selalu punya warning system terpisah
dari error system.

Peringatan yang dideteksi modul ini:
  1. Variabel dideklarasikan tapi tidak pernah dipakai (unused variable)
  2. Ekspresi kondisi yang nilainya statis selalu BENAR atau selalu SALAH
     (constant condition) — menandakan percabangan/loop yang mubazir
     atau berpotensi infinite loop
  3. Potensi pembagian dengan nol (division by zero) yang bisa dideteksi
     secara statis dari literal
  4. Potensi infinite loop: kondisi SELAMA yang counter-nya terdeteksi
     TIDAK PERNAH diubah sama sekali di dalam badan loop
"""

from analis_sintaksis import (
    Program, BuatVar, UbahVar, JikaStmt, SelamaStmt, TampilStmt,
    OperasiBiner, OperasiUnari, Literal, Identifikasi
)


class Peringatan:
    def __init__(self, kategori: str, pesan: str, baris: int = None):
        self.kategori = kategori
        self.pesan    = pesan
        self.baris    = baris

    def __str__(self):
        lokasi = f" (baris {self.baris})" if self.baris else ""
        return f"[PERINGATAN {self.kategori}]{lokasi}: {self.pesan}"


class PemeriksaPeringatan:
    """Menelusuri AST untuk mendeteksi pola-pola yang berpotensi bermasalah."""

    def __init__(self):
        self.daftar: list[Peringatan] = []
        self._variabel_dideklarasi: dict[str, int] = {}   # nama -> baris deklarasi
        self._variabel_dipakai: set = set()

    def periksa(self, ast: Program) -> list[Peringatan]:
        self._kumpulkan_pemakaian(ast)
        self._periksa_node(ast)
        self._periksa_variabel_tak_terpakai()
        return self.daftar

    # ── 1. Variabel tidak terpakai ────────────────────────────────────────────

    def _kumpulkan_pemakaian(self, node):
        """Telusuri seluruh AST untuk mencatat variabel apa saja yang DIBACA."""
        if isinstance(node, Program):
            for s in node.isi:
                self._kumpulkan_pemakaian(s)
        elif isinstance(node, BuatVar):
            self._variabel_dideklarasi[node.nama] = node.baris
            self._kumpulkan_pemakaian(node.eksp)
        elif isinstance(node, UbahVar):
            self._kumpulkan_pemakaian(node.eksp)
        elif isinstance(node, JikaStmt):
            self._kumpulkan_pemakaian(node.kondisi)
            for s in node.blok_ya:    self._kumpulkan_pemakaian(s)
            for s in node.blok_tidak: self._kumpulkan_pemakaian(s)
        elif isinstance(node, SelamaStmt):
            self._kumpulkan_pemakaian(node.kondisi)
            for s in node.isi: self._kumpulkan_pemakaian(s)
        elif isinstance(node, TampilStmt):
            self._kumpulkan_pemakaian(node.eksp)
        elif isinstance(node, OperasiBiner):
            self._kumpulkan_pemakaian(node.kiri)
            self._kumpulkan_pemakaian(node.kanan)
        elif isinstance(node, OperasiUnari):
            self._kumpulkan_pemakaian(node.operand)
        elif isinstance(node, Identifikasi):
            self._variabel_dipakai.add(node.nama)

    def _periksa_variabel_tak_terpakai(self):
        for nama, baris in self._variabel_dideklarasi.items():
            if nama not in self._variabel_dipakai:
                self.daftar.append(Peringatan(
                    "VARIABEL_TAK_TERPAKAI",
                    f"Variabel '{nama}' dideklarasikan tetapi tidak pernah dipakai "
                    f"(tidak dibaca di TAMPIL, ekspresi, atau kondisi mana pun).",
                    baris
                ))

    # ── 2, 3, 4: Telusuri pernyataan untuk kondisi statis, div-by-zero, infinite loop ─

    def _periksa_node(self, node):
        if isinstance(node, Program):
            for s in node.isi:
                self._periksa_node(s)

        elif isinstance(node, BuatVar):
            self._periksa_pembagian_nol(node.eksp, node.baris)

        elif isinstance(node, UbahVar):
            self._periksa_pembagian_nol(node.eksp, node.baris)

        elif isinstance(node, JikaStmt):
            self._periksa_kondisi_statis(node.kondisi, node.baris, "JIKA")
            self._periksa_pembagian_nol(node.kondisi, node.baris)
            for s in node.blok_ya:    self._periksa_node(s)
            for s in node.blok_tidak: self._periksa_node(s)

        elif isinstance(node, SelamaStmt):
            self._periksa_kondisi_statis(node.kondisi, node.baris, "SELAMA")
            self._periksa_pembagian_nol(node.kondisi, node.baris)
            self._periksa_potensi_infinite_loop(node)
            for s in node.isi: self._periksa_node(s)

        elif isinstance(node, TampilStmt):
            self._periksa_pembagian_nol(node.eksp, node.baris)

    def _nilai_literal(self, node):
        """Kembalikan nilai jika node adalah Literal angka/bool, None jika bukan."""
        if isinstance(node, Literal) and isinstance(node.nilai, (int, float, bool)):
            return node.nilai
        return None

    def _periksa_kondisi_statis(self, kondisi, baris, jenis_stmt):
        """Deteksi kondisi JIKA/SELAMA yang KEDUA sisi-nya literal (selalu pasti hasilnya)."""
        if not isinstance(kondisi, OperasiBiner):
            return
        v1 = self._nilai_literal(kondisi.kiri)
        v2 = self._nilai_literal(kondisi.kanan)
        if v1 is None or v2 is None:
            return

        cmp_ops = {
            'SAMA':        lambda x, y: x == y,
            'TIDAK_SAMA':  lambda x, y: x != y,
            'LEBIH_DARI':  lambda x, y: x > y,
            'KURANG_DARI': lambda x, y: x < y,
            'LEBIH_SAMA':  lambda x, y: x >= y,
            'KURANG_SAMA': lambda x, y: x <= y,
        }
        if kondisi.op not in cmp_ops:
            return
        hasil = cmp_ops[kondisi.op](v1, v2)
        kata = "BENAR" if hasil else "SALAH"
        self.daftar.append(Peringatan(
            "KONDISI_STATIS",
            f"Kondisi pada {jenis_stmt} selalu bernilai {kata} ({v1} {kondisi.op} {v2}). "
            f"{'Blok ini akan selalu dijalankan.' if hasil else 'Blok ini tidak akan pernah dijalankan — kode mati.'}",
            baris
        ))

    def _periksa_pembagian_nol(self, node, baris):
        """Telusuri ekspresi untuk operasi BAGI dengan pembagi 0 (literal)."""
        if isinstance(node, OperasiBiner):
            if node.op == 'BAGI':
                v2 = self._nilai_literal(node.kanan)
                if v2 == 0:
                    self.daftar.append(Peringatan(
                        "POTENSI_BAGI_NOL",
                        "Terdeteksi pembagian dengan nol (BAGI 0) yang akan menyebabkan "
                        "galat saat program dijalankan.",
                        baris
                    ))
            self._periksa_pembagian_nol(node.kiri, baris)
            self._periksa_pembagian_nol(node.kanan, baris)
        elif isinstance(node, OperasiUnari):
            self._periksa_pembagian_nol(node.operand, baris)

    def _periksa_potensi_infinite_loop(self, node: SelamaStmt):
        """
        Peringatkan jika kondisi loop memuat variabel yang TIDAK PERNAH
        diubah (di-UBAH) di dalam badan loop — berpotensi infinite loop.
        """
        variabel_di_kondisi = set()
        self._kumpulkan_identifikasi(node.kondisi, variabel_di_kondisi)

        variabel_diubah_dalam_loop = set()
        for s in node.isi:
            self._kumpulkan_variabel_diubah(s, variabel_diubah_dalam_loop)

        tidak_pernah_diubah = variabel_di_kondisi - variabel_diubah_dalam_loop
        if tidak_pernah_diubah:
            nama_nama = ", ".join(sorted(tidak_pernah_diubah))
            self.daftar.append(Peringatan(
                "POTENSI_INFINITE_LOOP",
                f"Variabel kondisi SELAMA ({nama_nama}) tidak pernah diubah "
                f"di dalam badan loop. Ini berpotensi menyebabkan perulangan tanpa akhir.",
                node.baris
            ))

    def _kumpulkan_identifikasi(self, node, kumpulan: set):
        if isinstance(node, Identifikasi):
            kumpulan.add(node.nama)
        elif isinstance(node, OperasiBiner):
            self._kumpulkan_identifikasi(node.kiri, kumpulan)
            self._kumpulkan_identifikasi(node.kanan, kumpulan)
        elif isinstance(node, OperasiUnari):
            self._kumpulkan_identifikasi(node.operand, kumpulan)

    def _kumpulkan_variabel_diubah(self, stmt, kumpulan: set):
        if isinstance(stmt, (BuatVar, UbahVar)):
            kumpulan.add(stmt.nama)
        elif isinstance(stmt, JikaStmt):
            for s in stmt.blok_ya:    self._kumpulkan_variabel_diubah(s, kumpulan)
            for s in stmt.blok_tidak: self._kumpulkan_variabel_diubah(s, kumpulan)
        elif isinstance(stmt, SelamaStmt):
            for s in stmt.isi: self._kumpulkan_variabel_diubah(s, kumpulan)
