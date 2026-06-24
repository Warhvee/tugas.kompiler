"""
FASE 3 — ANALISIS SEMANTIK (Semantic Analysis) — Level Profesional

Pemeriksaan yang dilakukan:
  - Variabel digunakan sebelum dideklarasikan (dengan saran nama serupa)
  - Variabel dideklarasikan ulang DI SCOPE YANG SAMA
  - Ketidakcocokan tipe data (mis: teks + angka)
  - Scope: variabel di dalam JIKA/SELAMA tidak bisa diakses di luar blok tersebut

Mendukung MULTIPLE ERROR DETECTION:
  Analisis tidak langsung berhenti di galat pertama. Semua galat
  dikumpulkan ke dalam PenanganGalat, baru dilaporkan sekaligus di akhir
  (mirip GCC/Clang), kecuali galat tersebut membuat analisis selanjutnya
  tidak mungkin dilanjutkan (mis. variabel yang gagal dibuat dipakai lagi).
"""

from analis_sintaksis import (
    Program, BuatVar, UbahVar, JikaStmt, SelamaStmt, TampilStmt,
    OperasiBiner, OperasiUnari, Literal, Identifikasi
)
from tabel_simbol import TabelSimbol
from penangan_galat import GalatKompiler, PenanganGalat


def _tipe_nilai(nilai) -> str:
    if isinstance(nilai, bool):          return 'logika'
    if isinstance(nilai, (int, float)):  return 'angka'
    if isinstance(nilai, str):           return 'teks'
    return 'tidak_diketahui'


def _kemiripan(a: str, b: str) -> float:
    """Hitung kemiripan sederhana dua string (rasio karakter sama berurutan)."""
    a, b = a.lower(), b.lower()
    if a == b:
        return 1.0
    sama = sum(1 for x, y in zip(a, b) if x == y)
    return sama / max(len(a), len(b))


class AnalisSemanTik:
    """FASE 3 — Analisis Semantik"""

    def __init__(self, tabel: TabelSimbol, penangan: PenanganGalat = None,
                 daftar_baris: list = None):
        self.tabel    = tabel
        self.penangan = penangan or PenanganGalat()
        self.daftar_baris = daftar_baris or []
        self._penghitung_jika   = 0
        self._penghitung_selama = 0

    def _teks_baris(self, no_baris) -> str:
        if no_baris and 1 <= no_baris <= len(self.daftar_baris):
            return self.daftar_baris[no_baris - 1]
        return ""

    def _galat(self, pesan, baris=None, kolom=None, saran=None) -> GalatKompiler:
        return GalatKompiler(
            "SEMANTIK", pesan, baris, kolom,
            baris_kode=self._teks_baris(baris),
            saran=saran
        )

    def _saran_variabel_mirip(self, nama_dicari: str) -> list:
        """Cari nama variabel di tabel simbol yang mirip dengan yang dicari."""
        kandidat = []
        for sim in self.tabel.semua().values():
            if sim.nama != nama_dicari and _kemiripan(sim.nama, nama_dicari) >= 0.6:
                kandidat.append(sim.nama)
        return kandidat

    def _daftar_variabel_tersedia(self) -> str:
        """Hanya tampilkan variabel yang BISA DIAKSES dari scope saat ini."""
        nama_nama = []
        for scope in self.tabel._rantai_scope():
            for sim in self.tabel._tabel.values():
                if sim.scope == scope and sim.nama not in nama_nama:
                    nama_nama.append(sim.nama)
        if not nama_nama:
            return "(belum ada variabel yang dapat diakses dari sini)"
        return ", ".join(nama_nama)

    def periksa(self, node):
        """Titik masuk analisis. Mengumpulkan semua galat sebelum berhenti."""
        try:
            self._periksa_node(node)
        except GalatKompiler as e:
            self.penangan.tambah(e)
        return self.penangan

    def _periksa_node(self, node):
        if isinstance(node, Program):
            for stmt in node.isi:
                try:
                    self._periksa_node(stmt)
                except GalatKompiler as e:
                    self.penangan.tambah(e)
                    # Lanjutkan ke pernyataan berikutnya (Error Recovery)
                    continue

        elif isinstance(node, BuatVar):
            # Cek: variabel sudah ada DI SCOPE YANG SAMA?
            if self.tabel.cari_di_scope_sendiri(node.nama):
                lama = self.tabel.cari_di_scope_sendiri(node.nama)
                raise self._galat(
                    f"Variabel '{node.nama}' sudah pernah dideklarasikan "
                    f"sebelumnya di scope '{lama.scope}' (baris {lama.baris}).",
                    node.baris, node.kolom,
                    saran=[
                        f"Gunakan UBAH {node.nama} JADI ... jika ingin mengubah nilainya.",
                        f"Atau gunakan nama variabel lain jika ini dimaksudkan sebagai variabel baru."
                    ]
                )
            tipe = self._tipe_eksp(node.eksp)
            self.tabel.definisi(node.nama, tipe, baris=node.baris)

        elif isinstance(node, UbahVar):
            sim = self.tabel.cari(node.nama)
            if not sim:
                mirip = self._saran_variabel_mirip(node.nama)
                saran = [f"Tambahkan deklarasi: BUAT {node.nama} SAMA_DENGAN 0  "
                         f"(atau nilai awal lain) sebelum baris ini."]
                if mirip:
                    saran.append(f"Apakah maksud Anda salah satu dari: {', '.join(mirip)}?")
                saran.append(f"Variabel yang tersedia saat ini: {self._daftar_variabel_tersedia()}")
                raise self._galat(
                    f"Variabel '{node.nama}' belum dideklarasikan.",
                    node.baris, node.kolom,
                    saran=saran
                )
            tipe_baru = self._tipe_eksp(node.eksp)
            if sim.tipe != tipe_baru and sim.tipe != 'tidak_diketahui':
                raise self._galat(
                    f"Ketidakcocokan tipe pada variabel '{node.nama}': "
                    f"variabel bertipe '{sim.tipe}', tetapi nilai baru bertipe '{tipe_baru}'.",
                    node.baris, node.kolom,
                    saran=[
                        f"Kompiler Nusantara bersifat strongly-typed: tipe variabel "
                        f"tidak bisa berubah setelah dideklarasikan.",
                        f"Gunakan variabel baru dengan BUAT jika perlu tipe '{tipe_baru}'."
                    ]
                )

        elif isinstance(node, JikaStmt):
            self._tipe_eksp(node.kondisi)

            self._penghitung_jika += 1
            id_blok = self._penghitung_jika

            # Masuk scope blok JIKA (then)
            self.tabel.masuk_scope(f"jika#{id_blok}")
            for s in node.blok_ya:
                try:
                    self._periksa_node(s)
                except GalatKompiler as e:
                    self.penangan.tambah(e)
            self.tabel.keluar_scope()

            # Masuk scope blok JIKA_TIDAK (else)
            if node.blok_tidak:
                self.tabel.masuk_scope(f"jika_tidak#{id_blok}")
                for s in node.blok_tidak:
                    try:
                        self._periksa_node(s)
                    except GalatKompiler as e:
                        self.penangan.tambah(e)
                self.tabel.keluar_scope()

        elif isinstance(node, SelamaStmt):
            self._tipe_eksp(node.kondisi)

            self._penghitung_selama += 1
            id_blok = self._penghitung_selama

            self.tabel.masuk_scope(f"selama#{id_blok}")
            for s in node.isi:
                try:
                    self._periksa_node(s)
                except GalatKompiler as e:
                    self.penangan.tambah(e)
            self.tabel.keluar_scope()

        elif isinstance(node, TampilStmt):
            self._tipe_eksp(node.eksp)

    def _tipe_eksp(self, node) -> str:
        if isinstance(node, Literal):
            return _tipe_nilai(node.nilai)

        elif isinstance(node, Identifikasi):
            sim = self.tabel.cari(node.nama)
            if not sim:
                mirip = self._saran_variabel_mirip(node.nama)
                saran = [f"Tambahkan deklarasi: BUAT {node.nama} SAMA_DENGAN ... "
                         f"sebelum baris ini."]
                if mirip:
                    saran.append(f"Apakah maksud Anda salah satu dari: {', '.join(mirip)}?")
                saran.append(f"Variabel yang tersedia saat ini: {self._daftar_variabel_tersedia()}")
                raise self._galat(
                    f"Variabel '{node.nama}' digunakan sebelum dideklarasikan.",
                    node.baris, node.kolom,
                    saran=saran
                )
            return sim.tipe

        elif isinstance(node, OperasiUnari):
            tipe = self._tipe_eksp(node.operand)
            if node.op == 'KURANG' and tipe != 'angka':
                raise self._galat(
                    f"Operator negatif (-) hanya berlaku untuk tipe 'angka', bukan '{tipe}'.",
                    saran=["Pastikan operand setelah tanda minus bertipe angka."]
                )
            return tipe

        elif isinstance(node, OperasiBiner):
            kt = self._tipe_eksp(node.kiri)
            kn = self._tipe_eksp(node.kanan)
            baris, kolom = self._lokasi_node(node.kiri)

            if node.op in ('TAMBAH', 'KURANG', 'KALI', 'BAGI'):
                if node.op == 'TAMBAH' and kt == 'teks' and kn == 'teks':
                    return 'teks'
                if kt != 'angka' or kn != 'angka':
                    raise self._galat(
                        f"Operator '{node.op}' tidak dapat diterapkan pada tipe "
                        f"'{kt}' dan '{kn}'.",
                        baris, kolom,
                        saran=[
                            "Kedua operand operator aritmetika harus bertipe 'angka'.",
                            "Teks hanya bisa digabung dengan operator TAMBAH, "
                            "dan hanya jika kedua sisi bertipe teks.",
                            f"Jika Anda ingin menggabungkan teks dan angka, ubah angka "
                            f"menjadi teks terlebih dahulu (mis. tulis sebagai \"...\")."
                        ]
                    )
                return 'angka'

            elif node.op in ('SAMA', 'TIDAK_SAMA', 'LEBIH_DARI',
                             'KURANG_DARI', 'LEBIH_SAMA', 'KURANG_SAMA'):
                if kt != kn:
                    raise self._galat(
                        f"Perbandingan '{node.op}' antara tipe '{kt}' dan '{kn}' "
                        f"tidak diperbolehkan.",
                        baris, kolom,
                        saran=["Pastikan kedua sisi operator perbandingan bertipe sama."]
                    )
                return 'logika'

        return 'tidak_diketahui'

    def _lokasi_node(self, node):
        """Ekstrak (baris, kolom) dari node ekspresi, jika ada."""
        if hasattr(node, 'baris'):
            return node.baris, getattr(node, 'kolom', None)
        if isinstance(node, OperasiBiner):
            return self._lokasi_node(node.kiri)
        if isinstance(node, OperasiUnari):
            return self._lokasi_node(node.operand)
        return None, None
