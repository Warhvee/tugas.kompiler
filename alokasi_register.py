"""
ALOKASI REGISTER (Register Allocation) — Algoritma Linear Scan

Compiler sungguhan tidak memberi setiap variabel sebuah register baru
(itu boros dan tidak realistis pada mesin nyata yang register-nya
terbatas). Modul ini mengimplementasikan strategi nyata:

  1. Live Range Analysis
     Untuk setiap variabel (temp maupun milik pengguna), tentukan rentang
     hidupnya: dari instruksi pertama ia DIBUAT (def) sampai instruksi
     TERAKHIR ia DIBACA (use). Di luar rentang itu, variabel sudah "mati"
     dan registernya bisa dipakai ulang oleh variabel lain.

  2. Linear Scan Register Allocation
     Algoritma ini memindai instruksi secara linear (urut), menjaga
     sejumlah register terbatas (mis. 4 register: R0-R3). Saat sebuah
     live range berakhir, register yang dipakainya dibebaskan dan boleh
     dipakai variabel lain. Jika register yang tersedia tidak cukup,
     variabel akan di-"spill" ke memori (MEM) — sama seperti compiler
     sungguhan menangani keterbatasan register fisik CPU.

Hasil dari modul ini adalah peta {nama_variabel: nama_register_atau_MEM}
yang dipakai oleh Fase 6 (Pembangkit Kode Akhir) untuk menghasilkan
Assembly Nusantara yang register-nya benar-benar dipakai ulang secara
efisien, bukan asal urut R0, R1, R2, ... tanpa strategi.
"""

from pembangkit_kode_antara import InstruksiKTA

JUMLAH_REGISTER = 4   # R0..R3 — sengaja dibatasi agar spill-to-memory teruji


class RentangHidup:
    """Rentang hidup (live range) satu variabel: dari indeks def sampai use terakhir."""

    def __init__(self, nama: str, mulai: int, akhir: int):
        self.nama  = nama
        self.mulai = mulai
        self.akhir = akhir
        self.register = None   # diisi 'R0'..'R3', atau None jika di-spill ke MEM

    def __repr__(self):
        lokasi = self.register if self.register else "MEM"
        return f"{self.nama}: [{self.mulai}-{self.akhir}] -> {lokasi}"


class AlokasiRegister:
    """Implementasi Linear Scan Register Allocation."""

    def __init__(self, instruksi: list[InstruksiKTA], jumlah_register: int = JUMLAH_REGISTER):
        self.instruksi = instruksi
        self.jumlah_register = jumlah_register
        self.rentang_hidup: list[RentangHidup] = []
        self.peta_alokasi: dict[str, str] = {}   # nama_variabel -> 'R0' atau 'MEM'
        self.catatan: list[str] = []

    # ── Langkah 1: Live Range Analysis ────────────────────────────────────────

    def _hitung_rentang_hidup(self):
        kemunculan: dict[str, list[int]] = {}

        for i, ins in enumerate(self.instruksi):
            # Variabel yang DIDEFINISIKAN (ditulis) di instruksi ini
            if ins.hasil and self._adalah_variabel(ins.hasil):
                kemunculan.setdefault(ins.hasil, []).append(i)
            # Variabel yang DIBACA di instruksi ini
            for arg in (ins.arg1, ins.arg2):
                if arg and self._adalah_variabel(arg):
                    kemunculan.setdefault(arg, []).append(i)

        for nama, indeks_list in kemunculan.items():
            mulai = min(indeks_list)
            akhir = max(indeks_list)
            self.rentang_hidup.append(RentangHidup(nama, mulai, akhir))

        # Urutkan berdasarkan titik mulai — syarat algoritma Linear Scan
        self.rentang_hidup.sort(key=lambda r: r.mulai)

    def _adalah_variabel(self, nama) -> bool:
        """True jika token ini nama variabel (bukan literal angka/teks/bool)."""
        if not isinstance(nama, str):
            return False
        if nama in ('True', 'False'):
            return False
        if nama.startswith('"') or nama.startswith("'"):
            return False
        try:
            float(nama)
            return False
        except ValueError:
            pass
        if nama.startswith('L') and nama[1:].isdigit():
            return False   # label, bukan variabel
        return True

    # ── Langkah 2: Linear Scan ────────────────────────────────────────────────

    def alokasikan(self) -> dict:
        self._hitung_rentang_hidup()

        register_bebas = [f"R{i}" for i in range(self.jumlah_register)]
        aktif: list[RentangHidup] = []   # rentang yang sedang memegang register

        for rentang in self.rentang_hidup:
            # 1) Bebaskan register dari rentang yang sudah "mati"
            #    (akhir hidupnya lebih kecil dari titik mulai rentang saat ini)
            masih_aktif = []
            for r in aktif:
                if r.akhir < rentang.mulai:
                    if r.register:
                        register_bebas.append(r.register)
                        self.catatan.append(
                            f"[Linear Scan] Register {r.register} dibebaskan "
                            f"setelah '{r.nama}' tidak dipakai lagi (instruksi #{r.akhir})"
                        )
                else:
                    masih_aktif.append(r)
            aktif = masih_aktif

            # 2) Alokasikan register untuk rentang saat ini
            if register_bebas:
                reg = register_bebas.pop(0)
                rentang.register = reg
                self.catatan.append(
                    f"[Linear Scan] '{rentang.nama}' dialokasikan ke {reg} "
                    f"(hidup dari instruksi #{rentang.mulai} s.d. #{rentang.akhir})"
                )
            else:
                # Tidak ada register tersisa → spill ke memori
                rentang.register = None
                self.catatan.append(
                    f"[Spill ke Memori] '{rentang.nama}' tidak mendapat register "
                    f"(semua {self.jumlah_register} register terpakai) — disimpan di MEM"
                )

            aktif.append(rentang)
            self.peta_alokasi[rentang.nama] = rentang.register or "MEM"

        return self.peta_alokasi

    def laporan(self) -> str:
        baris = ["=== ALOKASI REGISTER (Linear Scan) ==="]
        baris.append(f"Jumlah register tersedia: {self.jumlah_register} (R0-R{self.jumlah_register-1})")
        baris.append("")
        for c in self.catatan:
            baris.append(c)
        baris.append("")
        baris.append("Peta alokasi akhir:")
        for nama, lokasi in self.peta_alokasi.items():
            baris.append(f"  {nama:<12} -> {lokasi}")
        jumlah_spill = sum(1 for v in self.peta_alokasi.values() if v == "MEM")
        baris.append("")
        baris.append(f"Total variabel: {len(self.peta_alokasi)}, "
                     f"dialokasikan ke register: {len(self.peta_alokasi) - jumlah_spill}, "
                     f"di-spill ke memori: {jumlah_spill}")
        return "\n".join(baris)
