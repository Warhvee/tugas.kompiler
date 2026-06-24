"""
FASE 6 — PEMBANGKIT KODE AKHIR (Code Generation)
Menghasilkan representasi instruksi mesin virtual Nusantara (low-level),
lalu mengeksekusinya untuk menghasilkan output program.

Format instruksi mesin virtual (Assembly Nusantara):
  MUAT  R1, nilai          → muat nilai ke register
  SIMPAN reg, nama         → simpan nilai register ke memori
  TAMBAH R1, R2 -> R3      → operasi aritmetika
  LONCAT_BERSYARAT ...     → lompat jika kondisi salah
  LONCAT label             → lompat tanpa syarat
  CETAK R1                 → keluarkan nilai register ke layar
  [L1]:                    → penanda label
"""

from pembangkit_kode_antara import InstruksiKTA
from tabel_simbol import TabelSimbol


def _bersihkan_string(v) -> str:
    """Hapus tanda kutip dari string — output harus bersih."""
    if isinstance(v, str):
        return v.strip("'\"")
    if isinstance(v, bool):
        return 'BENAR' if v else 'SALAH'
    if isinstance(v, float) and v == int(v):
        return str(int(v))
    return str(v)


class PembangkitKodeAkhir:
    """FASE 6 — Pembangkit Kode Akhir"""

    def __init__(self, instruksi: list[InstruksiKTA], tabel: TabelSimbol,
                 peta_register: dict = None):
        self.instruksi = instruksi
        self.tabel     = tabel
        # peta_register: {nama_variabel: 'R0'/'R1'/.../'MEM'} hasil Linear Scan
        # Jika tidak diberikan, fallback ke MEM untuk semua (aman, tapi tanpa
        # manfaat alokasi register).
        self.peta_register = peta_register or {}

    def _lokasi(self, nama) -> str:
        """Kembalikan register hasil alokasi untuk suatu nama, atau MEM jika tidak ada."""
        return self.peta_register.get(nama, "MEM") if isinstance(nama, str) else None

    def _operand(self, nilai_mentah) -> str:
        """
        Render operand untuk ditampilkan di Assembly: jika operand adalah nama
        variabel yang punya alokasi register, tampilkan nama register tersebut;
        jika literal, tampilkan apa adanya; jika di-spill, tampilkan MEM[nama].
        """
        if nilai_mentah is None:
            return ""
        if not isinstance(nilai_mentah, str):
            return str(nilai_mentah)
        lokasi = self.peta_register.get(nilai_mentah)
        if lokasi is None:
            return str(nilai_mentah)   # literal (angka/teks/bool)
        if lokasi == "MEM":
            return f"MEM[{nilai_mentah}]"
        return lokasi   # nama register, mis. 'R2'

    # ── Bangkitkan Assembly Nusantara (representasi low-level) ────────────────

    def bangkit_kode_nusantara(self) -> str:
        """
        Hasilkan representasi instruksi mesin virtual internal Kompiler Nusantara.
        Format ini adalah 'Assembly Nusantara' — bahasa tingkat rendah buatan sendiri,
        yang dieksekusi oleh Mesin Virtual internal, bukan oleh Python secara langsung.

        Register yang ditampilkan di sini BUKAN penomoran asal urut, melainkan
        hasil alokasi Linear Scan Register Allocation (lihat alokasi_register.py)
        — variabel yang live range-nya tumpang tindih akan mendapat register
        berbeda, sedangkan variabel yang live range-nya tidak tumpang tindih
        akan memakai ULANG register yang sama untuk efisiensi.
        """
        baris = []
        baris.append("=== ASSEMBLY NUSANTARA (Instruksi Mesin Virtual) ===")
        if self.peta_register:
            baris.append("(Register hasil Linear Scan Register Allocation — lihat Fase 5)")
        baris.append("")

        for ins in self.instruksi:
            op = ins.op

            if op == 'SIMPAN':
                tujuan = self._lokasi(ins.hasil) or "MEM"
                sumber = self._operand(ins.arg1)
                if tujuan == "MEM":
                    baris.append(f"  SIMPAN {sumber} -> MEM[{ins.hasil}]")
                else:
                    baris.append(f"  MUAT   {tujuan}, {sumber}   ; {ins.hasil}")

            elif op in ('TAMBAH', 'KURANG', 'KALI', 'BAGI'):
                simbol = {'TAMBAH': 'ADD', 'KURANG': 'SUB', 'KALI': 'MUL', 'BAGI': 'DIV'}
                op1 = self._operand(ins.arg1)
                op2 = self._operand(ins.arg2)
                tujuan = self._lokasi(ins.hasil) or "MEM"
                baris.append(f"  {simbol[op]:<4}   {op1}, {op2} -> {tujuan}  ; {ins.hasil}")

            elif op in ('SAMA', 'TIDAK_SAMA', 'LEBIH_DARI',
                        'KURANG_DARI', 'LEBIH_SAMA', 'KURANG_SAMA'):
                simbol = {
                    'SAMA': 'CMP_EQ', 'TIDAK_SAMA': 'CMP_NEQ',
                    'LEBIH_DARI': 'CMP_GT', 'KURANG_DARI': 'CMP_LT',
                    'LEBIH_SAMA': 'CMP_GTE', 'KURANG_SAMA': 'CMP_LTE',
                }
                op1 = self._operand(ins.arg1)
                op2 = self._operand(ins.arg2)
                tujuan = self._lokasi(ins.hasil) or "MEM"
                baris.append(f"  {simbol[op]} {op1}, {op2} -> {tujuan}  ; {ins.hasil}")

            elif op == 'CETAK':
                operand = self._operand(ins.arg1)
                baris.append(f"  OUT    {operand}")

            elif op == 'JIKA_TIDAK':
                operand = self._operand(ins.arg1)
                baris.append(f"  LONCAT_BERSYARAT  BILA_SALAH {operand} -> [{ins.hasil}]")

            elif op == 'LOMPAT':
                baris.append(f"  LONCAT [{ins.hasil}]")

            elif op == 'LABEL':
                baris.append(f"[{ins.hasil}]:")

            elif op == 'NEG':
                operand = self._operand(ins.arg1)
                tujuan = self._lokasi(ins.hasil) or "MEM"
                baris.append(f"  NEG    {operand} -> {tujuan}  ; {ins.hasil}")

        baris.append("")
        baris.append("=== AKHIR ASSEMBLY NUSANTARA ===")
        return "\n".join(baris)

    # ── Eksekusi KTA oleh Mesin Virtual Internal ──────────────────────────────

    def jalankan(self) -> tuple[str, str]:
        """
        Mesin Virtual internal mengeksekusi KTA secara langsung.
        Output bersih — tidak ada tanda kutip, tidak ada sintaks Python.
        Kembalikan: (output_program, pesan_galat)
        """
        lingkungan: dict = {}
        keluaran:   list[str] = []

        # Inisialisasi memori dari Tabel Simbol
        for nama, sim in self.tabel.semua().items():
            if sim.tipe == 'angka':    lingkungan[nama] = 0
            elif sim.tipe == 'teks':   lingkungan[nama] = ""
            elif sim.tipe == 'logika': lingkungan[nama] = False
            else:                      lingkungan[nama] = None

        # Peta label → indeks instruksi
        peta_label: dict[str, int] = {}
        for idx, ins in enumerate(self.instruksi):
            if ins.op == 'LABEL':
                peta_label[ins.hasil] = idx

        def nilai(v):
            """Resolusi nilai: literal atau dari memori (lingkungan)."""
            if v is None: return None
            if isinstance(v, str):
                # String literal (dengan kutip)
                if (v.startswith('"') and v.endswith('"')) or \
                   (v.startswith("'") and v.endswith("'")):
                    return v[1:-1]
                if v == 'True':  return True
                if v == 'False': return False
                try: return int(v)
                except ValueError: pass
                try: return float(v)
                except ValueError: pass
                # Nama variabel → ambil dari memori
                return lingkungan.get(v, v)
            return v

        ip      = 0
        langkah = 0
        batas   = 10_000

        try:
            while ip < len(self.instruksi) and langkah < batas:
                langkah += 1
                ins = self.instruksi[ip]
                op  = ins.op

                if op == 'LABEL':
                    ip += 1; continue

                elif op == 'SIMPAN':
                    v = nilai(ins.arg1)
                    lingkungan[ins.hasil] = v
                    # Update nilai di Tabel Simbol (fix: nilai tidak None lagi)
                    self.tabel.perbarui(ins.hasil, v)

                elif op == 'NEG':
                    lingkungan[ins.hasil] = -nilai(ins.arg1)

                elif op in ('TAMBAH', 'KURANG', 'KALI', 'BAGI',
                            'SAMA', 'TIDAK_SAMA', 'LEBIH_DARI',
                            'KURANG_DARI', 'LEBIH_SAMA', 'KURANG_SAMA'):
                    a = nilai(ins.arg1)
                    b = nilai(ins.arg2)
                    ops = {
                        'TAMBAH':      lambda x, y: x + y,
                        'KURANG':      lambda x, y: x - y,
                        'KALI':        lambda x, y: x * y,
                        'BAGI':        lambda x, y: x / y,
                        'SAMA':        lambda x, y: x == y,
                        'TIDAK_SAMA':  lambda x, y: x != y,
                        'LEBIH_DARI':  lambda x, y: x > y,
                        'KURANG_DARI': lambda x, y: x < y,
                        'LEBIH_SAMA':  lambda x, y: x >= y,
                        'KURANG_SAMA': lambda x, y: x <= y,
                    }
                    lingkungan[ins.hasil] = ops[op](a, b)

                elif op == 'CETAK':
                    v = nilai(ins.arg1)
                    # ── OUTPUT BERSIH: hapus semua tanda kutip ──
                    teks_bersih = _bersihkan_string(v)
                    keluaran.append(f">> {teks_bersih}")

                elif op == 'JIKA_TIDAK':
                    if not nilai(ins.arg1):
                        target = ins.hasil
                        if target in peta_label:
                            ip = peta_label[target]
                            continue

                elif op == 'LOMPAT':
                    target = ins.hasil
                    if target in peta_label:
                        ip = peta_label[target]
                        continue

                ip += 1

            if langkah >= batas:
                return "\n".join(keluaran), \
                    "PERINGATAN: Perulangan melebihi batas aman (10.000 langkah)"

        except Exception as e:
            return "\n".join(keluaran), f"GALAT SAAT JALAN: {e}"

        return "\n".join(keluaran), ""
