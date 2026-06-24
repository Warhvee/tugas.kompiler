"""
TABEL SIMBOL (Symbol Table) — dengan Informasi Scope (Lingkup)

Setiap variabel kini mencatat di scope mana ia dideklarasikan.
Scope mengikuti struktur blok kode:
  - 'global'         : level program utama
  - 'jika#N'         : blok di dalam JIKA ke-N
  - 'jika_tidak#N'   : blok di dalam JIKA_TIDAK ke-N
  - 'selama#N'       : blok di dalam SELAMA ke-N

Pencarian variabel (cari) mengikuti aturan scope: dicari dulu di scope
saat ini, jika tidak ada, naik ke scope induk (parent), sampai ke 'global'.
Ini meniru perilaku lexical scoping pada bahasa pemrograman sungguhan.
"""


class Simbol:
    def __init__(self, nama: str, tipe: str, nilai=None, baris: int = None,
                 scope: str = 'global', alamat: int = None):
        self.nama   = nama
        self.tipe   = tipe
        self.nilai  = nilai
        self.baris  = baris
        self.scope  = scope     # lingkup tempat variabel ini dideklarasikan
        self.alamat = alamat    # alamat memori virtual (offset), diisi saat code generation

    def __repr__(self):
        return (f"Simbol(nama={self.nama!r}, tipe={self.tipe!r}, "
                f"nilai={self.nilai!r}, scope={self.scope!r}, alamat={self.alamat})")


class TabelSimbol:
    """
    Tabel Simbol dengan dukungan Scope berbentuk stack (tumpukan).
    Setiap kali masuk ke blok baru (JIKA/SELAMA), scope baru di-push.
    Setelah blok selesai diperiksa, scope di-pop kembali.
    """

    def __init__(self):
        self._tabel: dict[str, Simbol] = {}
        self._tumpukan_scope: list[str] = ['global']
        self._penghitung_alamat = 0

    # ── Manajemen Scope ───────────────────────────────────────────────────────

    def scope_sekarang(self) -> str:
        return self._tumpukan_scope[-1]

    def masuk_scope(self, nama_scope: str):
        """Masuk ke scope baru (push), dipanggil saat memasuki blok JIKA/SELAMA."""
        self._tumpukan_scope.append(nama_scope)

    def keluar_scope(self):
        """Keluar dari scope saat ini (pop), dipanggil saat blok selesai diperiksa."""
        if len(self._tumpukan_scope) > 1:
            self._tumpukan_scope.pop()

    def _rantai_scope(self) -> list:
        """Kembalikan rantai scope dari scope sekarang naik ke 'global'."""
        return list(reversed(self._tumpukan_scope))

    # ── Operasi Simbol ─────────────────────────────────────────────────────────

    def definisi(self, nama: str, tipe: str, nilai=None, baris: int = None):
        """Definisikan variabel baru di scope SAAT INI."""
        scope = self.scope_sekarang()
        kunci = f"{scope}::{nama}"
        self._tabel[kunci] = Simbol(
            nama, tipe, nilai, baris, scope=scope, alamat=self._penghitung_alamat
        )
        self._penghitung_alamat += 1

    def cari_di_scope_sendiri(self, nama: str) -> "Simbol | None":
        """Cari variabel HANYA di scope saat ini (untuk cek deklarasi ulang)."""
        kunci = f"{self.scope_sekarang()}::{nama}"
        return self._tabel.get(kunci)

    def cari(self, nama: str) -> "Simbol | None":
        """
        Cari variabel mengikuti aturan scope: mulai dari scope saat ini,
        lalu naik ke scope induk, sampai ke 'global'.
        """
        for scope in self._rantai_scope():
            kunci = f"{scope}::{nama}"
            if kunci in self._tabel:
                return self._tabel[kunci]
        return None

    def perbarui(self, nama: str, nilai):
        """Perbarui nilai variabel di scope mana pun ia ditemukan."""
        for scope in self._rantai_scope():
            kunci = f"{scope}::{nama}"
            if kunci in self._tabel:
                self._tabel[kunci].nilai = nilai
                return

    def tampilkan(self) -> str:
        if not self._tabel:
            return "  (kosong)"
        baris = []
        baris.append(f"  {'Nama':<12} {'Tipe':<9} {'Scope':<14} {'Alamat':<8} {'Nilai'}")
        baris.append("  " + "-" * 60)
        for s in self._tabel.values():
            baris.append(f"  {s.nama:<12} {s.tipe:<9} {s.scope:<14} {f'MEM[{s.alamat}]':<8} {s.nilai}")
        return "\n".join(baris)

    def semua(self) -> dict:
        """Kembalikan dict {nama_variabel: Simbol} — dipakai oleh fase eksekusi."""
        hasil = {}
        for sim in self._tabel.values():
            hasil[sim.nama] = sim
        return hasil

    def semua_dengan_kunci_scope(self) -> dict:
        """Kembalikan dict lengkap dengan kunci 'scope::nama' (untuk debug/inspeksi)."""
        return dict(self._tabel)
