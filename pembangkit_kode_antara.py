"""
FASE 4 — PEMBANGKIT KODE ANTARA (Intermediate Code Generation)
Menghasilkan Kode Tiga Alamat (KTA) — representasi netral mesin.

Format KTA:
  tmp1 = a TAMBAH b
  tmp2 = tmp1 KALI c
  JIKA_TIDAK kondisi LOMPAT L1
  LABEL L1
  CETAK x
"""

from analis_sintaksis import (
    Program, BuatVar, UbahVar, JikaStmt, SelamaStmt, TampilStmt,
    OperasiBiner, OperasiUnari, Literal, Identifikasi
)
from pembongkar_loop import PembongkarLoop


class InstruksiKTA:
    def __init__(self, op, arg1=None, arg2=None, hasil=None):
        self.op    = op
        self.arg1  = arg1
        self.arg2  = arg2
        self.hasil = hasil

    def __str__(self):
        if self.op == 'SIMPAN':
            return f"  {self.hasil} = {self.arg1}"
        elif self.op in ('TAMBAH','KURANG','KALI','BAGI',
                         'SAMA','TIDAK_SAMA','LEBIH_DARI',
                         'KURANG_DARI','LEBIH_SAMA','KURANG_SAMA'):
            simbol = {
                'TAMBAH':'+','KURANG':'-','KALI':'*','BAGI':'/',
                'SAMA':'==','TIDAK_SAMA':'!=',
                'LEBIH_DARI':'>','KURANG_DARI':'<',
                'LEBIH_SAMA':'>=','KURANG_SAMA':'<=',
            }
            return f"  {self.hasil} = {self.arg1} {simbol.get(self.op,self.op)} {self.arg2}"
        elif self.op == 'JIKA_TIDAK':
            return f"  JIKA_TIDAK {self.arg1} LOMPAT {self.hasil}"
        elif self.op == 'LOMPAT':
            return f"  LOMPAT {self.hasil}"
        elif self.op == 'LABEL':
            return f"{self.hasil}:"
        elif self.op == 'CETAK':
            return f"  CETAK {self.arg1}"
        elif self.op == 'NEG':
            return f"  {self.hasil} = -{self.arg1}"
        return f"  {self.op} {self.arg1} {self.arg2} -> {self.hasil}"


class PembangkitKodeAntara:
    """FASE 4 — Pembangkit Kode Antara"""

    def __init__(self, aktifkan_unroll: bool = True):
        self.instruksi: list[InstruksiKTA] = []
        self._hitung_tmp   = 0
        self._hitung_label = 0
        self.aktifkan_unroll = aktifkan_unroll
        self.pembongkar = PembongkarLoop()
        # Lacak nilai konstan literal dari variabel yang sudah dilihat sejauh ini
        # (dipakai khusus untuk mendeteksi pola loop yang aman dibongkar).
        self._nilai_konstan_terlihat: dict = {}

    def _tmp_baru(self) -> str:
        self._hitung_tmp += 1
        return f"tmp{self._hitung_tmp}"

    def _label_baru(self) -> str:
        self._hitung_label += 1
        return f"L{self._hitung_label}"

    def _emit(self, op, arg1=None, arg2=None, hasil=None) -> InstruksiKTA:
        ins = InstruksiKTA(op, arg1, arg2, hasil)
        self.instruksi.append(ins)
        return ins

    def bangkit(self, node) -> list:
        if isinstance(node, Program):
            for stmt in node.isi:
                self.bangkit(stmt)

        elif isinstance(node, BuatVar):
            val = self._eksp(node.eksp)
            self._emit('SIMPAN', arg1=val, hasil=node.nama)
            self._catat_jika_konstan(node.nama, node.eksp)

        elif isinstance(node, UbahVar):
            val = self._eksp(node.eksp)
            self._emit('SIMPAN', arg1=val, hasil=node.nama)
            # UBAH biasanya membuat variabel tidak lagi konstan tunggal,
            # kecuali jika kebetulan diisi literal lagi — tetap dicatat ulang.
            self._catat_jika_konstan(node.nama, node.eksp)

        elif isinstance(node, TampilStmt):
            val = self._eksp(node.eksp)
            self._emit('CETAK', arg1=val)

        elif isinstance(node, JikaStmt):
            kondisi  = self._eksp(node.kondisi)
            L_tidak  = self._label_baru()
            L_akhir  = self._label_baru()
            self._emit('JIKA_TIDAK', arg1=kondisi, hasil=L_tidak)
            for s in node.blok_ya:
                self.bangkit(s)
            self._emit('LOMPAT', hasil=L_akhir)
            self._emit('LABEL',  hasil=L_tidak)
            for s in node.blok_tidak:
                self.bangkit(s)
            self._emit('LABEL',  hasil=L_akhir)

        elif isinstance(node, SelamaStmt):
            # Coba Loop Unrolling dulu jika diaktifkan dan polanya dikenali.
            if self.aktifkan_unroll:
                hasil_bongkar = self.pembongkar.coba_bongkar(
                    node, dict(self._nilai_konstan_terlihat)
                )
                if hasil_bongkar is not None:
                    for stmt in hasil_bongkar:
                        if stmt is not None:
                            self.bangkit(stmt)
                    return self.instruksi

            # Fallback: bangkitkan SELAMA biasa (dengan label & lompatan)
            L_mulai = self._label_baru()
            L_akhir = self._label_baru()
            self._emit('LABEL', hasil=L_mulai)
            kondisi = self._eksp(node.kondisi)
            self._emit('JIKA_TIDAK', arg1=kondisi, hasil=L_akhir)
            for s in node.isi:
                self.bangkit(s)
            self._emit('LOMPAT', hasil=L_mulai)
            self._emit('LABEL',  hasil=L_akhir)
            # Variabel counter loop tidak lagi konstan setelah loop biasa berjalan
            self._nilai_konstan_terlihat.clear()

        return self.instruksi

    def _catat_jika_konstan(self, nama: str, eksp):
        """Catat nilai literal jika ekspresi BuatVar/UbahVar adalah literal murni."""
        if isinstance(eksp, Literal) and isinstance(eksp.nilai, (int, float)):
            self._nilai_konstan_terlihat[nama] = eksp.nilai
        elif nama in self._nilai_konstan_terlihat:
            del self._nilai_konstan_terlihat[nama]

    def _eksp(self, node) -> str:
        if isinstance(node, Literal):
            return repr(node.nilai)

        elif isinstance(node, Identifikasi):
            return node.nama

        elif isinstance(node, OperasiUnari):
            operand = self._eksp(node.operand)
            t = self._tmp_baru()
            self._emit('NEG', arg1=operand, hasil=t)
            return t

        elif isinstance(node, OperasiBiner):
            kiri  = self._eksp(node.kiri)
            kanan = self._eksp(node.kanan)
            t = self._tmp_baru()
            self._emit(node.op, arg1=kiri, arg2=kanan, hasil=t)
            return t

        return '?'

    def cetak_kta(self) -> str:
        return "\n".join(str(i) for i in self.instruksi)

    def laporan_unroll(self) -> str:
        if not self.pembongkar.catatan:
            return ""
        return "\n".join(self.pembongkar.catatan)
