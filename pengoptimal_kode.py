"""
FASE 5 — PENGOPTIMAL KODE (Code Optimization) — Versi Agresif

Teknik yang diimplementasikan, dijalankan berulang (iteratif) hingga konvergen:

  1. Reduksi Kekuatan (Strength Reduction)
     Operasi yang "mahal" digantikan operasi yang "murah" secara semantik
     identik. Karena Kompiler Nusantara bekerja di level instruksi abstrak
     (bukan biner), reduksi di sini berfokus pada penyederhanaan aljabar:
       x KALI 0   → 0
       x KALI 1   → x        (tidak perlu instruksi KALI sama sekali)
       x TAMBAH 0 → x
       x KURANG 0 → x
       0 BAGI x   → 0   (selama x bukan 0)
       x BAGI 1   → x
     Penyederhanaan ini menghapus instruksi yang tidak memberi efek apa pun,
     sehingga jumlah instruksi yang dieksekusi mesin virtual berkurang.

  2. Pelipatan Konstanta (Constant Folding)
     Ekspresi konstan dihitung di waktu kompilasi.
     Contoh: 3 KALI 7 → 21

  3. Propagasi Konstanta Agresif (Aggressive Constant Propagation)
     Tidak hanya temp variable — variabel ASLI milik pengguna yang
     nilainya terbukti konstan (tidak pernah diubah ulang dengan nilai
     non-konstan sebelum titik pakai) juga digantikan langsung dengan
     nilainya. Proses ini diulang berkali-kali (multi-pass) sehingga
     rantai seperti:
         x = 100
         tmp1 = 21
         y = tmp1
         tmp2 = x - y
         hasil = tmp2
     bisa runtut menjadi:
         hasil = 79
     Catatan: variabel di dalam SELAMA (loop) yang bermutasi setiap
     iterasi TIDAK dipropagasi, karena nilainya tidak konstan sepanjang
     eksekusi — ini mencegah hasil yang salah pada perulangan.

  4. Dead Code Elimination (Eliminasi Kode Mati) berbasis Live Variable
     Analysis: instruksi SIMPAN ke suatu variabel dihapus jika variabel
     tersebut TIDAK PERNAH dibaca lagi di seluruh sisa program (kecuali
     ia adalah variabel pengguna yang dicetak via TAMPIL, atau dipakai
     sebagai kondisi percabangan/loop).
     Selain itu, instruksi LOMPAT yang menuju label tepat di baris
     berikutnya juga dihapus (tidak berguna).
"""

from pembangkit_kode_antara import InstruksiKTA

OP_ARITMETIKA  = ('TAMBAH', 'KURANG', 'KALI', 'BAGI')
OP_PERBANDINGAN = ('SAMA', 'TIDAK_SAMA', 'LEBIH_DARI',
                    'KURANG_DARI', 'LEBIH_SAMA', 'KURANG_SAMA')
OP_BINER = OP_ARITMETIKA + OP_PERBANDINGAN


class PengoptimalKode:
    """FASE 5 — Pengoptimal Kode"""

    def __init__(self, instruksi: list[InstruksiKTA]):
        self.instruksi = list(instruksi)
        self.catatan: list[str] = []

    def optimalkan(self) -> list[InstruksiKTA]:
        sebelum = len(self.instruksi)

        # Jalankan semua teknik berulang sampai tidak ada perubahan lagi
        # (fixed-point iteration) — inilah yang membuat optimasi "agresif"
        # dan mampu merunut rantai panjang seperti pada contoh dosen.
        for _ in range(10):
            sebelum_pass = self._tanda_tangan()
            self.instruksi = self._reduksi_kekuatan(self.instruksi)
            self.instruksi = self._pelipatan_konstanta(self.instruksi)
            self.instruksi = self._propagasi_konstanta_agresif(self.instruksi)
            self.instruksi = self._hapus_kode_mati_label(self.instruksi)
            self.instruksi = self._eliminasi_variabel_mati(self.instruksi)
            if self._tanda_tangan() == sebelum_pass:
                break

        sesudah = len(self.instruksi)
        dihapus = sebelum - sesudah

        if not self.catatan:
            self.catatan.append("[Info] Tidak ada peluang optimasi pada kode ini.")
        self.catatan.append("")
        self.catatan.append(f"Instruksi sebelum optimasi : {sebelum}")
        self.catatan.append(f"Instruksi sesudah optimasi : {sesudah}")
        self.catatan.append(f"Instruksi dihapus          : {dihapus}")
        return self.instruksi

    def _tanda_tangan(self) -> str:
        """Representasi string dari kondisi instruksi saat ini, untuk deteksi konvergensi."""
        return "|".join(f"{i.op}:{i.arg1}:{i.arg2}:{i.hasil}" for i in self.instruksi)

    # ── 1. Reduksi Kekuatan (Strength Reduction) ──────────────────────────────

    def _reduksi_kekuatan(self, instrs: list) -> list:
        """
        Sederhanakan operasi aljabar yang hasilnya bisa dipastikan tanpa
        perlu menghitung sama sekali (identitas matematis):
          x KALI 0   → 0
          0 KALI x   → 0
          x KALI 1   → x   (instruksi KALI dihapus, x dipakai langsung)
          1 KALI x   → x
          x TAMBAH 0 → x
          0 TAMBAH x → x
          x KURANG 0 → x
          0 BAGI x   → 0
          x BAGI 1   → x
        """
        hasil = []
        for ins in instrs:
            if ins.op in OP_ARITMETIKA:
                v1 = self._coba_literal(ins.arg1)
                v2 = self._coba_literal(ins.arg2)

                # x KALI 0 atau 0 KALI x → 0
                if ins.op == 'KALI' and (v1 == 0 or v2 == 0):
                    hasil.append(InstruksiKTA('SIMPAN', arg1=repr(0), hasil=ins.hasil))
                    self.catatan.append(
                        f"[Reduksi Kekuatan] {ins.hasil} = {ins.arg1} x {ins.arg2} → 0 "
                        f"(perkalian dengan nol)"
                    )
                    continue

                # x KALI 1 → x  /  1 KALI x → x
                if ins.op == 'KALI' and v2 == 1:
                    hasil.append(InstruksiKTA('SIMPAN', arg1=ins.arg1, hasil=ins.hasil))
                    self.catatan.append(
                        f"[Reduksi Kekuatan] {ins.hasil} = {ins.arg1} x 1 → {ins.arg1} "
                        f"(perkalian dengan satu dihilangkan)"
                    )
                    continue
                if ins.op == 'KALI' and v1 == 1:
                    hasil.append(InstruksiKTA('SIMPAN', arg1=ins.arg2, hasil=ins.hasil))
                    self.catatan.append(
                        f"[Reduksi Kekuatan] {ins.hasil} = 1 x {ins.arg2} → {ins.arg2} "
                        f"(perkalian dengan satu dihilangkan)"
                    )
                    continue

                # x TAMBAH 0 → x  /  0 TAMBAH x → x
                if ins.op == 'TAMBAH' and v2 == 0:
                    hasil.append(InstruksiKTA('SIMPAN', arg1=ins.arg1, hasil=ins.hasil))
                    self.catatan.append(
                        f"[Reduksi Kekuatan] {ins.hasil} = {ins.arg1} + 0 → {ins.arg1} "
                        f"(penjumlahan dengan nol dihilangkan)"
                    )
                    continue
                if ins.op == 'TAMBAH' and v1 == 0:
                    hasil.append(InstruksiKTA('SIMPAN', arg1=ins.arg2, hasil=ins.hasil))
                    self.catatan.append(
                        f"[Reduksi Kekuatan] {ins.hasil} = 0 + {ins.arg2} → {ins.arg2} "
                        f"(penjumlahan dengan nol dihilangkan)"
                    )
                    continue

                # x KURANG 0 → x
                if ins.op == 'KURANG' and v2 == 0:
                    hasil.append(InstruksiKTA('SIMPAN', arg1=ins.arg1, hasil=ins.hasil))
                    self.catatan.append(
                        f"[Reduksi Kekuatan] {ins.hasil} = {ins.arg1} - 0 → {ins.arg1} "
                        f"(pengurangan dengan nol dihilangkan)"
                    )
                    continue

                # 0 BAGI x → 0  (x dianggap bukan nol; pembagian 0/0 dibiarkan apa adanya)
                if ins.op == 'BAGI' and v1 == 0 and v2 != 0:
                    hasil.append(InstruksiKTA('SIMPAN', arg1=repr(0), hasil=ins.hasil))
                    self.catatan.append(
                        f"[Reduksi Kekuatan] {ins.hasil} = 0 / {ins.arg2} → 0"
                    )
                    continue

                # x BAGI 1 → x
                if ins.op == 'BAGI' and v2 == 1:
                    hasil.append(InstruksiKTA('SIMPAN', arg1=ins.arg1, hasil=ins.hasil))
                    self.catatan.append(
                        f"[Reduksi Kekuatan] {ins.hasil} = {ins.arg1} / 1 → {ins.arg1} "
                        f"(pembagian dengan satu dihilangkan)"
                    )
                    continue

            hasil.append(ins)
        return hasil

    # ── 2. Pelipatan Konstanta ────────────────────────────────────────────────

    def _pelipatan_konstanta(self, instrs: list) -> list:
        hasil = []
        for ins in instrs:
            if ins.op in OP_BINER:
                v1 = self._coba_literal(ins.arg1)
                v2 = self._coba_literal(ins.arg2)
                if v1 is not None and v2 is not None:
                    terlipat = self._hitung(ins.op, v1, v2)
                    if terlipat is not None:
                        baru = InstruksiKTA('SIMPAN', arg1=repr(terlipat), hasil=ins.hasil)
                        hasil.append(baru)
                        simbol_op = {
                            'TAMBAH': '+', 'KURANG': '-', 'KALI': 'x', 'BAGI': '/',
                            'SAMA': '==', 'TIDAK_SAMA': '!=',
                            'LEBIH_DARI': '>', 'KURANG_DARI': '<',
                            'LEBIH_SAMA': '>=', 'KURANG_SAMA': '<=',
                        }
                        teks = (f"[Pelipatan Konstanta] {ins.hasil} = {v1} "
                                f"{simbol_op.get(ins.op, ins.op)} {v2}  →  {repr(terlipat)}")
                        if teks not in self.catatan:
                            self.catatan.append(teks)
                        continue
            hasil.append(ins)
        return hasil

    def _coba_literal(self, val):
        if val is None: return None
        if val in ('True', 'False'): return val == 'True'
        try: return int(val)
        except (ValueError, TypeError): pass
        try: return float(val)
        except (ValueError, TypeError): pass
        return None

    def _hitung(self, op, a, b):
        try:
            ops = {
                'TAMBAH':      lambda x, y: x + y,
                'KURANG':      lambda x, y: x - y,
                'KALI':        lambda x, y: x * y,
                'BAGI':        lambda x, y: x / y if y != 0 else None,
                'SAMA':        lambda x, y: x == y,
                'TIDAK_SAMA':  lambda x, y: x != y,
                'LEBIH_DARI':  lambda x, y: x > y,
                'KURANG_DARI': lambda x, y: x < y,
                'LEBIH_SAMA':  lambda x, y: x >= y,
                'KURANG_SAMA': lambda x, y: x <= y,
            }
            return ops[op](a, b) if op in ops else None
        except Exception:
            return None

    # ── 3. Propagasi Konstanta Agresif ────────────────────────────────────────

    def _variabel_dimutasi_lebih_dari_sekali(self, instrs: list) -> set:
        """
        Cari semua nama (temp ATAU variabel user) yang menerima SIMPAN
        lebih dari sekali — variabel seperti ini TIDAK AMAN dipropagasi
        sebagai konstanta tunggal (mis. variabel counter di dalam loop).
        """
        hitung = {}
        for ins in instrs:
            if ins.op == 'SIMPAN':
                hitung[ins.hasil] = hitung.get(ins.hasil, 0) + 1
            elif ins.op in OP_BINER or ins.op == 'NEG':
                hitung[ins.hasil] = hitung.get(ins.hasil, 0) + 1
        return {nama for nama, jumlah in hitung.items() if jumlah > 1}

    def _propagasi_konstanta_agresif(self, instrs: list) -> list:
        """
        Lacak semua variabel (temp maupun milik user) yang nilainya
        sebuah literal konstan TUNGGAL (hanya di-SIMPAN sekali dengan
        nilai literal di seluruh program), lalu gantikan semua
        pemakaiannya langsung dengan nilai tersebut.
        """
        termutasi = self._variabel_dimutasi_lebih_dari_sekali(instrs)

        peta_konstan: dict[str, str] = {}
        for ins in instrs:
            if ins.op == 'SIMPAN' and ins.hasil not in termutasi:
                if self._coba_literal(ins.arg1) is not None:
                    peta_konstan[ins.hasil] = ins.arg1

        hasil = []
        for ins in instrs:
            arg1_baru = ins.arg1
            arg2_baru = ins.arg2

            if isinstance(ins.arg1, str) and ins.arg1 in peta_konstan:
                arg1_baru = peta_konstan[ins.arg1]
            if isinstance(ins.arg2, str) and ins.arg2 in peta_konstan:
                arg2_baru = peta_konstan[ins.arg2]

            if arg1_baru != ins.arg1:
                self.catatan.append(f"[Propagasi Konstanta] '{ins.arg1}' digantikan langsung dengan {arg1_baru}")
            if arg2_baru != ins.arg2:
                self.catatan.append(f"[Propagasi Konstanta] '{ins.arg2}' digantikan langsung dengan {arg2_baru}")

            # Jika instruksi SIMPAN ini sendiri menyalin dari variabel konstan,
            # dan variabel TUJUAN-nya sendiri juga akan jadi konstan tunggal,
            # biarkan fixed-point berikutnya yang menyederhanakan lebih lanjut.
            hasil.append(InstruksiKTA(ins.op, arg1_baru, arg2_baru, ins.hasil))

        return hasil

    # ── 4a. Hapus LOMPAT yang tidak berguna ───────────────────────────────────

    def _hapus_kode_mati_label(self, instrs: list) -> list:
        hasil = []
        for i, ins in enumerate(instrs):
            if ins.op == 'LOMPAT':
                berikut = instrs[i + 1] if i + 1 < len(instrs) else None
                if berikut and berikut.op == 'LABEL' and berikut.hasil == ins.hasil:
                    teks = f"[Kode Mati] Hapus 'LOMPAT {ins.hasil}' (label tujuan tepat di baris berikutnya)"
                    if teks not in self.catatan:
                        self.catatan.append(teks)
                    continue
            hasil.append(ins)
        return hasil

    # ── 4b. Eliminasi variabel/instruksi mati (live variable analysis) ───────

    def _kumpulkan_variabel_dipakai(self, instrs: list) -> set:
        """Kumpulkan semua nama variabel yang DIBACA sebagai arg1/arg2 di mana pun."""
        dipakai = set()
        for ins in instrs:
            if isinstance(ins.arg1, str) and not self._coba_literal(ins.arg1) is not None \
               and not (ins.arg1.startswith('"') if ins.arg1 else False):
                dipakai.add(ins.arg1)
            if isinstance(ins.arg2, str):
                dipakai.add(ins.arg2)
            if ins.op in ('JIKA_TIDAK',) and isinstance(ins.arg1, str):
                dipakai.add(ins.arg1)
        return dipakai

    def _eliminasi_variabel_mati(self, instrs: list) -> list:
        """
        Hapus instruksi SIMPAN/operasi biner ke variabel TEMP (tmpN) yang
        hasilnya tidak pernah dipakai lagi di instruksi mana pun setelah itu.
        Variabel milik USER (bukan tmp) tidak dihapus walau tidak dipakai,
        karena bisa jadi memang sengaja dideklarasikan untuk TAMPIL nanti
        atau untuk keterbacaan kode — hanya temp hasil compiler yang aman
        dihapus otomatis.
        """
        dipakai = self._kumpulkan_variabel_dipakai(instrs)

        hasil = []
        for ins in instrs:
            if ins.hasil and self._adalah_tmp(ins.hasil) and ins.hasil not in dipakai:
                if ins.op in ('SIMPAN', 'NEG') or ins.op in OP_BINER:
                    teks = f"[Eliminasi Kode Mati] Hapus '{ins.hasil} = ...' — tidak pernah dipakai"
                    if teks not in self.catatan:
                        self.catatan.append(teks)
                    continue
            hasil.append(ins)
        return hasil

    def _adalah_tmp(self, nama) -> bool:
        return isinstance(nama, str) and nama.startswith('tmp') and nama[3:].isdigit()

    # ── Output ─────────────────────────────────────────────────────────────────

    def cetak_kta(self) -> str:
        return "\n".join(str(i) for i in self.instruksi)

    def laporan_optimasi(self) -> str:
        return "\n".join(self.catatan) if self.catatan else "Tidak ada perubahan."
