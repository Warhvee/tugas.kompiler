"""
LOOP UNROLLING (Pembongkaran Perulangan)

Loop dengan jumlah iterasi yang DIKETAHUI di waktu kompilasi (mis. SELAMA
dengan counter konstan dan langkah konstan) bisa "dibongkar" menjadi
salinan instruksi berurutan tanpa percabangan. Ini menghilangkan overhead
pengecekan kondisi dan lompatan (branching) di setiap iterasi, sehingga
mesin virtual berjalan lebih cepat — sesuai prinsip Loop Unrolling pada
compiler sungguhan.

Pendekatan yang diambil di sini bersifat KONSERVATIF dan AMAN:
  - Hanya loop SELAMA dengan pola berikut yang dibongkar:
        BUAT/UBAH <var> diinisialisasi dengan literal konstan SEBELUM loop
        Kondisi loop: <var> <pembanding> <batas_konstan>
        Di akhir badan loop: <var> diubah dengan langkah konstan (mis. +1)
  - Jumlah iterasi maksimum yang dibongkar dibatasi (mis. <= 8 iterasi)
    agar kode hasil unrolling tidak meledak menjadi sangat panjang.
  - Jika pola tidak dikenali persis, loop TIDAK disentuh sama sekali
    (fallback aman) — lebih baik tidak mengoptimasi daripada salah optimasi.

Karena ini murni transformasi pada AST (sebelum masuk ke Kode Antara),
modul ini bekerja di level pernyataan SelamaStmt, lalu menghasilkan
list pernyataan pengganti (badan loop yang sudah digandakan N kali).
"""

from analis_sintaksis import (
    SelamaStmt, BuatVar, UbahVar, OperasiBiner, Literal, Identifikasi
)

BATAS_MAKSIMUM_UNROLL = 8   # jangan bongkar loop yang iterasinya terlalu banyak


class PembongkarLoop:
    """Mendeteksi pola loop SELAMA yang iterasinya diketahui, dan membongkarnya."""

    def __init__(self):
        self.catatan: list[str] = []

    def coba_bongkar(self, node_selama: SelamaStmt, nilai_awal_diketahui: dict) -> list:
        """
        Coba bongkar satu SelamaStmt. Mengembalikan:
          - list pernyataan pengganti (hasil unroll) jika berhasil
          - None jika pola tidak dikenali / tidak aman dibongkar
        `nilai_awal_diketahui` adalah dict {nama_var: nilai} dari variabel
        yang sudah dipastikan konstan SEBELUM loop ini (didapat dari
        analisis pernyataan-pernyataan sebelumnya).
        """
        info = self._kenali_pola(node_selama, nilai_awal_diketahui)
        if info is None:
            return None

        var_counter, nilai_awal, batas, op_banding, langkah, op_ubah = info

        jumlah_iterasi = self._hitung_jumlah_iterasi(nilai_awal, batas, op_banding, langkah)
        if jumlah_iterasi is None or jumlah_iterasi <= 0:
            return None
        if jumlah_iterasi > BATAS_MAKSIMUM_UNROLL:
            self.catatan.append(
                f"[Loop Unrolling] Dilewati: loop '{var_counter}' butuh {jumlah_iterasi} "
                f"iterasi (melebihi batas {BATAS_MAKSIMUM_UNROLL}), tetap pakai SELAMA biasa."
            )
            return None

        # Bongkar: gandakan badan loop sebanyak jumlah_iterasi, dengan counter
        # diganti literal konstan pada setiap salinan (agar bisa difolding lebih lanjut).
        pernyataan_hasil = []
        nilai_sekarang = nilai_awal
        for i in range(jumlah_iterasi):
            for stmt in node_selama.isi:
                pernyataan_hasil.append(
                    self._substitusi_variabel(stmt, var_counter, nilai_sekarang)
                )
            nilai_sekarang = self._hitung(op_ubah, nilai_sekarang, langkah)

        self.catatan.append(
            f"[Loop Unrolling] Loop '{var_counter}' dibongkar menjadi {jumlah_iterasi} "
            f"salinan langsung (tanpa percabangan/label), karena iterasinya pasti diketahui."
        )
        return pernyataan_hasil

    # ── Pengenalan pola loop sederhana ────────────────────────────────────────

    def _kenali_pola(self, node: SelamaStmt, nilai_awal_diketahui: dict):
        """
        Kenali pola: SELAMA (var OP_BANDING batas_konstan) LAKUKAN { ... ; UBAH var JADI var OP_UBAH langkah }
        Mengembalikan tuple (var, nilai_awal, batas, op_banding, langkah, op_ubah) atau None.
        """
        kondisi = node.kondisi
        if not isinstance(kondisi, OperasiBiner):
            return None
        if not isinstance(kondisi.kiri, Identifikasi):
            return None

        var_counter = kondisi.kiri.nama
        if var_counter not in nilai_awal_diketahui:
            return None   # nilai awal counter tidak diketahui sebagai konstanta

        if not isinstance(kondisi.kanan, Literal) or not isinstance(kondisi.kanan.nilai, (int, float)):
            return None   # batas tidak konstan

        batas = kondisi.kanan.nilai
        op_banding = kondisi.op
        nilai_awal = nilai_awal_diketahui[var_counter]

        # Cari instruksi UBAH <var_counter> JADI <var_counter> OP langkah_konstan
        # di akhir badan loop (pola paling umum: increment/decrement di baris terakhir)
        if not node.isi:
            return None
        terakhir = node.isi[-1]
        if not isinstance(terakhir, UbahVar) or terakhir.nama != var_counter:
            return None
        if not isinstance(terakhir.eksp, OperasiBiner):
            return None
        if not isinstance(terakhir.eksp.kiri, Identifikasi) or terakhir.eksp.kiri.nama != var_counter:
            return None
        if not isinstance(terakhir.eksp.kanan, Literal) or not isinstance(terakhir.eksp.kanan.nilai, (int, float)):
            return None

        langkah = terakhir.eksp.kanan.nilai
        op_ubah = terakhir.eksp.op

        return (var_counter, nilai_awal, batas, op_banding, langkah, op_ubah)

    def _hitung_jumlah_iterasi(self, nilai_awal, batas, op_banding, langkah) -> int:
        """Hitung berapa kali loop akan berjalan, dengan simulasi langsung (aman & sederhana)."""
        cmp_ops = {
            'SAMA':        lambda x, y: x == y,
            'TIDAK_SAMA':  lambda x, y: x != y,
            'LEBIH_DARI':  lambda x, y: x > y,
            'KURANG_DARI': lambda x, y: x < y,
            'LEBIH_SAMA':  lambda x, y: x >= y,
            'KURANG_SAMA': lambda x, y: x <= y,
        }
        if op_banding not in cmp_ops or langkah == 0:
            return None

        nilai = nilai_awal
        jumlah = 0
        batas_pengaman = BATAS_MAKSIMUM_UNROLL + 1
        while cmp_ops[op_banding](nilai, batas) and jumlah <= batas_pengaman:
            nilai = nilai + langkah  # asumsi op_ubah adalah TAMBAH; KURANG ditangani via langkah negatif
            jumlah += 1
        if jumlah > batas_pengaman:
            return None
        return jumlah

    def _hitung(self, op, a, b):
        if op == 'TAMBAH': return a + b
        if op == 'KURANG': return a - b
        if op == 'KALI':   return a * b
        if op == 'BAGI':   return a / b
        return a

    def _substitusi_variabel(self, stmt, nama_var: str, nilai_konstan):
        """
        Kembalikan SALINAN pernyataan dengan setiap pemakaian `nama_var`
        di dalam ekspresinya diganti literal `nilai_konstan`.
        Penugasan ke variabel LAIN (bukan nama_var) tetap dipertahankan apa adanya,
        supaya badan loop yang punya efek samping (seperti TAMPIL/UBAH var lain)
        tetap benar di setiap salinan.
        """
        if isinstance(stmt, BuatVar):
            return BuatVar(stmt.nama, self._substitusi_eksp(stmt.eksp, nama_var, nilai_konstan),
                           stmt.baris, getattr(stmt, 'kolom', None))
        elif isinstance(stmt, UbahVar):
            if stmt.nama == nama_var:
                # Ini instruksi increment counter — tidak perlu disalin ke badan
                # hasil unroll karena counter sudah "dibekukan" jadi literal per salinan.
                return None
            return UbahVar(stmt.nama, self._substitusi_eksp(stmt.eksp, nama_var, nilai_konstan),
                           stmt.baris, getattr(stmt, 'kolom', None))
        else:
            # TampilStmt dan node lain: substitusi ekspresi di dalamnya
            from analis_sintaksis import TampilStmt
            if isinstance(stmt, TampilStmt):
                return TampilStmt(self._substitusi_eksp(stmt.eksp, nama_var, nilai_konstan),
                                  stmt.baris, getattr(stmt, 'kolom', None))
            return stmt

    def _substitusi_eksp(self, node, nama_var: str, nilai_konstan):
        if isinstance(node, Identifikasi):
            if node.nama == nama_var:
                return Literal(nilai_konstan)
            return node
        elif isinstance(node, OperasiBiner):
            return OperasiBiner(
                self._substitusi_eksp(node.kiri, nama_var, nilai_konstan),
                node.op,
                self._substitusi_eksp(node.kanan, nama_var, nilai_konstan)
            )
        return node
