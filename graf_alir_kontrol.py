"""
ANALISIS BASIC BLOCK & CONTROL FLOW GRAPH (CFG)

Basic Block adalah barisan instruksi KTA tanpa percabangan di dalamnya —
hanya instruksi pertama yang bisa jadi tujuan lompatan (entry point), dan
hanya instruksi terakhir yang bisa melompat keluar (exit point).

Aturan pembentukan Basic Block:
  1. Instruksi pertama program adalah awal sebuah blok baru.
  2. Instruksi setelah LABEL adalah awal sebuah blok baru
     (karena LABEL adalah target lompatan).
  3. Instruksi setelah LOMPAT atau JIKA_TIDAK adalah awal sebuah blok baru
     (karena instruksi tersebut bisa mengubah aliran kontrol).

Control Flow Graph (CFG) adalah graf yang menghubungkan blok-blok ini
berdasarkan kemungkinan aliran eksekusi (edge): blok A → blok B berarti
eksekusi bisa berpindah dari A ke B.

CFG ini menjadi fondasi untuk:
  - Loop Unrolling (mendeteksi struktur loop dari edge balik/back-edge)
  - Register Allocation (Live Range Analysis butuh tahu blok mana yang
    saling terhubung untuk menghitung rentang hidup sebuah variabel)
  - Optimasi lanjutan lain (Loop-Invariant Code Motion, dll.)
"""

from pembangkit_kode_antara import InstruksiKTA


class BasicBlock:
    """Satu Basic Block: barisan instruksi KTA tanpa percabangan internal."""

    def __init__(self, id_blok: int, instruksi: list, label: str = None):
        self.id        = id_blok
        self.instruksi = instruksi      # list[InstruksiKTA] milik blok ini
        self.label     = label          # nama LABEL yang menandai blok ini (jika ada)
        self.berikut:  list[int] = []   # id blok tujuan (successor) dalam CFG
        self.sebelum:  list[int] = []   # id blok asal (predecessor) dalam CFG

    def __repr__(self):
        nama = self.label or f"B{self.id}"
        return f"BasicBlock({nama}, {len(self.instruksi)} instruksi)"

    def cetak(self) -> str:
        nama = self.label or f"B{self.id}"
        baris = [f"[{nama}]  (penerus: {self.berikut}, pendahulu: {self.sebelum})"]
        for ins in self.instruksi:
            baris.append(f"    {ins}")
        return "\n".join(baris)


class GrafAlirKontrol:
    """
    Control Flow Graph (CFG) — membangun & menyimpan relasi antar Basic Block.
    """

    def __init__(self, instruksi: list[InstruksiKTA]):
        self.instruksi_asli = instruksi
        self.blok: list[BasicBlock] = []
        self._peta_label_ke_blok: dict[str, int] = {}

    def bangun(self) -> list[BasicBlock]:
        self._bentuk_basic_block()
        self._hubungkan_edge()
        return self.blok

    # ── Langkah 1: Bentuk Basic Block ─────────────────────────────────────────

    def _bentuk_basic_block(self):
        instrs = self.instruksi_asli
        if not instrs:
            return

        titik_awal = {0}  # indeks instruksi yang menjadi AWAL sebuah blok baru

        for i, ins in enumerate(instrs):
            if ins.op == 'LABEL':
                titik_awal.add(i)
            if ins.op in ('LOMPAT', 'JIKA_TIDAK') and i + 1 < len(instrs):
                titik_awal.add(i + 1)

        titik_awal_terurut = sorted(titik_awal)

        for idx, awal in enumerate(titik_awal_terurut):
            akhir = (titik_awal_terurut[idx + 1]
                     if idx + 1 < len(titik_awal_terurut)
                     else len(instrs))
            potongan = instrs[awal:akhir]
            label = potongan[0].hasil if potongan and potongan[0].op == 'LABEL' else None

            blok = BasicBlock(idx, potongan, label)
            self.blok.append(blok)
            if label:
                self._peta_label_ke_blok[label] = idx

    # ── Langkah 2: Hubungkan Edge (relasi antar blok) ─────────────────────────

    def _hubungkan_edge(self):
        for i, blok in enumerate(self.blok):
            if not blok.instruksi:
                continue
            instr_akhir = blok.instruksi[-1]

            if instr_akhir.op == 'LOMPAT':
                target_id = self._peta_label_ke_blok.get(instr_akhir.hasil)
                if target_id is not None:
                    self._tambah_edge(i, target_id)

            elif instr_akhir.op == 'JIKA_TIDAK':
                # Edge 1: jika kondisi salah → loncat ke label tujuan
                target_id = self._peta_label_ke_blok.get(instr_akhir.hasil)
                if target_id is not None:
                    self._tambah_edge(i, target_id)
                # Edge 2: jika kondisi benar → lanjut ke blok berikutnya (fall-through)
                if i + 1 < len(self.blok):
                    self._tambah_edge(i, i + 1)

            else:
                # Instruksi biasa (bukan lompatan) → fall-through ke blok berikutnya
                if i + 1 < len(self.blok):
                    self._tambah_edge(i, i + 1)

    def _tambah_edge(self, dari_id: int, ke_id: int):
        if ke_id not in self.blok[dari_id].berikut:
            self.blok[dari_id].berikut.append(ke_id)
        if dari_id not in self.blok[ke_id].sebelum:
            self.blok[ke_id].sebelum.append(dari_id)

    # ── Deteksi Loop sederhana via Back-Edge ──────────────────────────────────

    def deteksi_loop(self) -> list[tuple]:
        """
        Deteksi back-edge: edge dari blok B ke blok A dengan id(A) <= id(B).
        Back-edge mengindikasikan struktur loop (blok B melompat balik ke A).
        Mengembalikan list pasangan (id_awal_loop, id_akhir_loop).
        """
        loop_ditemukan = []
        for blok in self.blok:
            for target_id in blok.berikut:
                if target_id <= blok.id:
                    loop_ditemukan.append((target_id, blok.id))
        return loop_ditemukan

    def cetak_cfg(self) -> str:
        baris = ["=== CONTROL FLOW GRAPH (Basic Block) ==="]
        for blok in self.blok:
            baris.append("")
            baris.append(blok.cetak())
        loop = self.deteksi_loop()
        if loop:
            baris.append("")
            baris.append(f"Loop terdeteksi (back-edge): {loop}")
        return "\n".join(baris)
