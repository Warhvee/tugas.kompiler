"""
FASE 2 — ANALISIS SINTAKSIS (Syntax Analysis)
Membangun Pohon Sintaks Abstrak (AST) dari token hasil Analisis Leksikal.

Setiap galat yang dilempar dari fase ini kini menyertakan kolom dan
cuplikan baris kode sumber, sehingga Penangan Galat bisa menampilkan
pointer '^' yang menunjuk tepat ke posisi kesalahan.

Tata bahasa (Grammar):
  program       → pernyataan*
  pernyataan    → buat_var | ubah_var | jika_stmt | selama_stmt | tampil_stmt
  buat_var      → BUAT NAMA SAMA_DENGAN ekspresi
  ubah_var      → UBAH NAMA JADI ekspresi
  jika_stmt     → JIKA BUKA ekspresi TUTUP MAKA BUKA_BLOK pernyataan* TUTUP_BLOK
                  (JIKA_TIDAK BUKA_BLOK pernyataan* TUTUP_BLOK)?
  selama_stmt   → SELAMA BUKA ekspresi TUTUP LAKUKAN BUKA_BLOK pernyataan* TUTUP_BLOK
  tampil_stmt   → TAMPIL ekspresi
  ekspresi      → perbandingan
  perbandingan  → suku ( (SAMA|TIDAK_SAMA|LEBIH_DARI|KURANG_DARI|LEBIH_SAMA|KURANG_SAMA) suku )*
  suku          → faktor ( (TAMBAH|KURANG) faktor )*
  faktor        → primer ( (KALI|BAGI) primer )*
  primer        → ANGKA | TEKS | BENAR | SALAH | NAMA | BUKA ekspresi TUTUP
"""

from penangan_galat import GalatKompiler


# ── Node-node AST ─────────────────────────────────────────────────────────────
# Setiap node pernyataan kini membawa juga 'kolom', selain 'baris', agar
# tracing galat semantik di fase berikutnya tetap presisi.

class NodeAST: pass

class Program(NodeAST):
    def __init__(self, isi):         self.isi = isi

class BuatVar(NodeAST):
    def __init__(self, nama, eksp, baris, kolom=None):
        self.nama = nama; self.eksp = eksp; self.baris = baris; self.kolom = kolom

class UbahVar(NodeAST):
    def __init__(self, nama, eksp, baris, kolom=None):
        self.nama = nama; self.eksp = eksp; self.baris = baris; self.kolom = kolom

class JikaStmt(NodeAST):
    def __init__(self, kondisi, blok_ya, blok_tidak, baris, kolom=None):
        self.kondisi = kondisi; self.blok_ya = blok_ya
        self.blok_tidak = blok_tidak; self.baris = baris; self.kolom = kolom

class SelamaStmt(NodeAST):
    def __init__(self, kondisi, isi, baris, kolom=None):
        self.kondisi = kondisi; self.isi = isi; self.baris = baris; self.kolom = kolom

class TampilStmt(NodeAST):
    def __init__(self, eksp, baris, kolom=None):
        self.eksp = eksp; self.baris = baris; self.kolom = kolom

class OperasiBiner(NodeAST):
    def __init__(self, kiri, op, kanan):
        self.kiri = kiri; self.op = op; self.kanan = kanan

class OperasiUnari(NodeAST):
    def __init__(self, op, operand):   self.op = op; self.operand = operand

class Literal(NodeAST):
    def __init__(self, nilai):         self.nilai = nilai

class Identifikasi(NodeAST):
    def __init__(self, nama, baris, kolom=None):
        self.nama = nama; self.baris = baris; self.kolom = kolom


# ── Parser ────────────────────────────────────────────────────────────────────

class AnalisSintaksis:
    """FASE 2 — Analisis Sintaksis"""

    def __init__(self, token: list, daftar_baris: list = None):
        self.token = token
        self.pos   = 0
        # daftar_baris dipakai untuk menyusun cuplikan kode pada galat
        self.daftar_baris = daftar_baris or []

    def _ambil_teks_baris(self, no_baris: int) -> str:
        if no_baris and 1 <= no_baris <= len(self.daftar_baris):
            return self.daftar_baris[no_baris - 1]
        return ""

    def _galat(self, pesan: str, tok=None, saran: list = None) -> GalatKompiler:
        baris = tok.baris if tok else None
        kolom = tok.kolom if tok else None
        return GalatKompiler(
            "SINTAKSIS", pesan, baris, kolom,
            baris_kode=self._ambil_teks_baris(baris),
            saran=saran
        )

    def _sekarang(self):
        return self.token[self.pos] if self.pos < len(self.token) else None

    def _sebelumnya(self):
        return self.token[self.pos - 1] if self.pos > 0 else None

    def _ambil(self, jenis_harap=None):
        tok = self._sekarang()
        if tok is None:
            tok_acuan = self._sebelumnya()
            raise self._galat(
                f"Kode berhenti tiba-tiba, diharapkan '{jenis_harap}' tetapi kode sudah berakhir.",
                tok_acuan,
                saran=[f"Periksa apakah ada '{jenis_harap}' yang terlupa di akhir baris ini.",
                       "Pastikan setiap blok '{' memiliki pasangan '}' penutup."]
            )
        if jenis_harap and tok.jenis != jenis_harap:
            raise self._galat(
                f"Diharapkan '{jenis_harap}', tetapi ditemukan '{tok.jenis}' ('{tok.nilai}')",
                tok,
                saran=self._saran_token_tak_sesuai(jenis_harap, tok)
            )
        self.pos += 1
        return tok

    def _saran_token_tak_sesuai(self, jenis_harap: str, tok) -> list:
        """Berikan saran kontekstual berdasarkan jenis token yang diharapkan."""
        saran = []
        if jenis_harap == 'SAMA_DENGAN':
            saran.append(f"Gunakan kata kunci 'SAMA_DENGAN' setelah nama variabel, "
                         f"contoh: BUAT nama SAMA_DENGAN 10")
        elif jenis_harap == 'JADI':
            saran.append(f"Gunakan kata kunci 'JADI' setelah nama variabel pada UBAH, "
                         f"contoh: UBAH nama JADI 10")
        elif jenis_harap == 'NAMA':
            saran.append(f"'{tok.nilai}' bukan nama variabel yang sah. "
                         f"Nama variabel tidak boleh berupa kata kunci bahasa Nusantara.")
        elif jenis_harap == 'TUTUP_BLOK':
            saran.append("Pastikan setiap '{' memiliki '}' penutup yang sesuai.")
        elif jenis_harap == 'BUKA':
            saran.append("Kondisi pada JIKA/SELAMA harus diapit tanda kurung, contoh: JIKA (x LEBIH_DARI 5)")
        else:
            saran.append(f"Periksa kembali penulisan kode di sekitar '{tok.nilai}'.")
        return saran

    def _cocok(self, *jenis):
        tok = self._sekarang()
        if tok and tok.jenis in jenis:
            self.pos += 1
            return tok
        return None

    # ── Aturan grammar ────────────────────────────────────────────────────────

    def urai(self) -> Program:
        isi = []
        while self._sekarang():
            isi.append(self._pernyataan())
        return Program(isi)

    def _pernyataan(self):
        tok = self._sekarang()
        if tok is None:
            raise self._galat("Pernyataan tidak lengkap di akhir kode.", self._sebelumnya())

        if tok.jenis == 'BUAT':
            return self._buat_var()
        elif tok.jenis == 'UBAH':
            return self._ubah_var()
        elif tok.jenis == 'JIKA':
            return self._jika_stmt()
        elif tok.jenis == 'SELAMA':
            return self._selama_stmt()
        elif tok.jenis == 'TAMPIL':
            return self._tampil_stmt()
        raise self._galat(
            f"Kata '{tok.nilai}' tidak dikenal sebagai awal pernyataan.",
            tok,
            saran=["Setiap pernyataan harus diawali dengan: BUAT, UBAH, JIKA, SELAMA, atau TAMPIL.",
                   f"Apakah Anda lupa salah satu kata kunci tersebut sebelum '{tok.nilai}'?"]
        )

    def _buat_var(self):
        tok_awal = self._sekarang()
        self._ambil('BUAT')
        nama = self._ambil('NAMA')
        self._ambil('SAMA_DENGAN')
        eksp = self._ekspresi()
        return BuatVar(nama.nilai, eksp, tok_awal.baris, tok_awal.kolom)

    def _ubah_var(self):
        tok_awal = self._sekarang()
        self._ambil('UBAH')
        nama = self._ambil('NAMA')
        self._ambil('JADI')
        eksp = self._ekspresi()
        return UbahVar(nama.nilai, eksp, tok_awal.baris, tok_awal.kolom)

    def _jika_stmt(self):
        tok_awal = self._sekarang()
        self._ambil('JIKA')
        self._ambil('BUKA')
        kondisi = self._ekspresi()
        self._ambil('TUTUP')
        self._ambil('MAKA')
        self._ambil('BUKA_BLOK')
        blok_ya = []
        while self._sekarang() and self._sekarang().jenis != 'TUTUP_BLOK':
            blok_ya.append(self._pernyataan())
        self._ambil('TUTUP_BLOK')

        blok_tidak = []
        if self._sekarang() and self._sekarang().jenis == 'JIKA_TIDAK':
            self._ambil('JIKA_TIDAK')
            self._ambil('BUKA_BLOK')
            while self._sekarang() and self._sekarang().jenis != 'TUTUP_BLOK':
                blok_tidak.append(self._pernyataan())
            self._ambil('TUTUP_BLOK')

        return JikaStmt(kondisi, blok_ya, blok_tidak, tok_awal.baris, tok_awal.kolom)

    def _selama_stmt(self):
        tok_awal = self._sekarang()
        self._ambil('SELAMA')
        self._ambil('BUKA')
        kondisi = self._ekspresi()
        self._ambil('TUTUP')
        self._ambil('LAKUKAN')
        self._ambil('BUKA_BLOK')
        isi = []
        while self._sekarang() and self._sekarang().jenis != 'TUTUP_BLOK':
            isi.append(self._pernyataan())
        self._ambil('TUTUP_BLOK')
        return SelamaStmt(kondisi, isi, tok_awal.baris, tok_awal.kolom)

    def _tampil_stmt(self):
        tok_awal = self._sekarang()
        self._ambil('TAMPIL')
        eksp = self._ekspresi()
        return TampilStmt(eksp, tok_awal.baris, tok_awal.kolom)

    def _ekspresi(self):
        return self._perbandingan()

    def _perbandingan(self):
        kiri = self._suku()
        while True:
            op = self._cocok('SAMA', 'TIDAK_SAMA', 'LEBIH_DARI',
                             'KURANG_DARI', 'LEBIH_SAMA', 'KURANG_SAMA')
            if not op:
                break
            kanan = self._suku()
            kiri  = OperasiBiner(kiri, op.jenis, kanan)
        return kiri

    def _suku(self):
        kiri = self._faktor()
        while True:
            op = self._cocok('TAMBAH', 'KURANG')
            if not op:
                break
            kanan = self._faktor()
            kiri  = OperasiBiner(kiri, op.jenis, kanan)
        return kiri

    def _faktor(self):
        kiri = self._primer()
        while True:
            op = self._cocok('KALI', 'BAGI')
            if not op:
                break
            kanan = self._primer()
            kiri  = OperasiBiner(kiri, op.jenis, kanan)
        return kiri

    def _primer(self):
        tok = self._sekarang()
        if tok is None:
            raise self._galat(
                "Ekspresi tidak lengkap, kode berakhir tiba-tiba.",
                self._sebelumnya(),
                saran=["Pastikan setiap ekspresi memiliki nilai/variabel setelah operator."]
            )

        if tok.jenis == 'ANGKA':
            self.pos += 1; return Literal(tok.nilai)
        elif tok.jenis == 'TEKS':
            self.pos += 1; return Literal(tok.nilai)
        elif tok.jenis in ('BENAR', 'SALAH'):
            self.pos += 1; return Literal(tok.nilai)
        elif tok.jenis == 'NAMA':
            self.pos += 1; return Identifikasi(tok.nilai, tok.baris, tok.kolom)
        elif tok.jenis == 'BUKA':
            self._ambil('BUKA')
            node = self._ekspresi()
            self._ambil('TUTUP')
            return node
        raise self._galat(
            f"Token tidak terduga: '{tok.nilai}' (jenis: {tok.jenis})",
            tok,
            saran=["Periksa apakah ada simbol atau kata yang salah ketik di sekitar sini."]
        )
