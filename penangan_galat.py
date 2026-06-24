"""
PENANGAN GALAT (Error Handler) — Level Profesional
Menangani semua kesalahan di setiap fase kompiler dengan:
  - Lokasi presisi: baris DAN kolom
  - Pointer visual '^' yang menunjuk tepat ke posisi error
  - Cuplikan baris kode sumber yang bermasalah
  - Saran perbaikan yang spesifik berdasarkan konteks (bukan saran generik)
  - Dukungan Multiple Error Detection: galat dikumpulkan, tidak langsung berhenti
"""


class GalatKompiler(Exception):
    """
    Representasi satu galat kompilasi.

    Parameter:
      fase     : nama fase tempat galat ditemukan (LEKSIKAL/SINTAKSIS/SEMANTIK)
      pesan    : pesan inti galat
      baris    : nomor baris (opsional)
      kolom    : nomor kolom (opsional)
      baris_kode : isi teks baris sumber yang bermasalah (opsional, untuk cuplikan)
      saran    : daftar string saran perbaikan spesifik (opsional)
    """

    def __init__(self, fase: str, pesan: str, baris: int = None, kolom: int = None,
                 baris_kode: str = None, saran: list = None):
        self.fase       = fase
        self.pesan      = pesan
        self.baris      = baris
        self.kolom      = kolom
        self.baris_kode = baris_kode
        self.saran      = saran or []
        super().__init__(self._ringkas())

    def _ringkas(self) -> str:
        lokasi = ""
        if self.baris and self.kolom:
            lokasi = f" (baris {self.baris}, kolom {self.kolom})"
        elif self.baris:
            lokasi = f" (baris {self.baris})"
        return f"[GALAT {self.fase}]{lokasi}: {self.pesan}"

    def __str__(self):
        return self._ringkas()

    def laporan_lengkap(self) -> str:
        """
        Hasilkan laporan galat lengkap ala compiler profesional:

          [GALAT SINTAKSIS] (baris 2, kolom 11): Diharapkan 'SAMA_DENGAN' ...

            2 │ BUAT nilai itu SAMA_DENGAN 10
                        ^
            Saran:
              1. ...
              2. ...
        """
        baris_laporan = [self._ringkas()]

        if self.baris_kode is not None and self.kolom:
            no_str   = str(self.baris)
            indent   = " " * len(no_str)
            baris_laporan.append("")
            baris_laporan.append(f"  {no_str} │ {self.baris_kode}")
            # posisi pointer: panjang prefix "  {no_str} │ " + (kolom-1)
            prefix_len = len(f"  {no_str} │ ")
            pointer = " " * (prefix_len + max(self.kolom - 1, 0)) + "^"
            baris_laporan.append(pointer)

        if self.saran:
            baris_laporan.append("")
            baris_laporan.append("  Saran perbaikan:")
            for i, s in enumerate(self.saran, 1):
                baris_laporan.append(f"    {i}. {s}")

        return "\n".join(baris_laporan)


class PenanganGalat:
    """
    Mengelola seluruh galat yang muncul selama kompilasi.
    Mendukung Multiple Error Detection — galat dikumpulkan dulu,
    dilaporkan semua sekaligus di akhir (seperti GCC / Clang),
    bukan langsung berhenti di galat pertama.
    """

    def __init__(self):
        self.daftar_galat: list[GalatKompiler] = []
        self.daftar_peringatan: list[str] = []

    def tambah(self, galat: GalatKompiler):
        self.daftar_galat.append(galat)

    def tambah_peringatan(self, teks: str):
        self.daftar_peringatan.append(teks)

    def ada_galat(self) -> bool:
        return len(self.daftar_galat) > 0

    def ada_peringatan(self) -> bool:
        return len(self.daftar_peringatan) > 0

    def jumlah_galat(self) -> int:
        return len(self.daftar_galat)

    def laporan(self) -> str:
        if not self.daftar_galat:
            return "Tidak ada galat."
        bagian = []
        for i, g in enumerate(self.daftar_galat, 1):
            bagian.append(f"── Galat #{i} ──")
            bagian.append(g.laporan_lengkap())
            bagian.append("")
        bagian.append(f"Total: {len(self.daftar_galat)} galat ditemukan.")
        return "\n".join(bagian)
