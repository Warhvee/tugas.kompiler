# 🇮🇩 KOMPILER NUSANTARA — v5.0 (Tahap 1 + Tahap 2 + Aplikasi Desktop)
### Compiler dengan Bahasa Masukan & Keluaran Bahasa Indonesia Sendiri

---

## 🖥️ BARU: Aplikasi Desktop (GUI)

Selain mode terminal (`main.py`), kini tersedia **aplikasi desktop modern**
(`gui_aplikasi.py`) — tampil sebagai **jendela program asli** (bukan
website/browser/localhost), dibangun dengan CustomTkinter.

**Semua 14 menu contoh + mode "Tulis kode sendiri" bisa dijalankan dari GUI ini**,
dan hasil kompilasinya bisa **diunduh/disimpan sebagai file `.txt`** dengan satu klik.

### Cara menjalankan aplikasi desktop:
```
pip install -r requirements.txt
python gui_aplikasi.py
```

### Cara menjadikan file `.exe` (Windows):
Lihat panduan lengkap di **`PANDUAN_EXE.md`** — proses build `.exe` memakai
PyInstaller, dan hanya bisa dilakukan di komputer Windows.

> **Catatan penting:** GUI ini **tidak mengubah satu baris pun** logic compiler
> di `main.py` dan seluruh fase (Lexical, Syntax, Semantic, dst). GUI hanya
> membungkus fungsi `kompilasi()` yang sudah ada dan menampilkan hasilnya di
> jendela desktop, plus menambahkan fitur unduh file.

---

## Apa yang Baru di v4.0 (Tahap 2 — Optimasi Lanjutan)

| # | Perbaikan | Status |
|---|-----------|--------|
| 1 | Strength Reduction (x KALI 1, x TAMBAH 0, dll) | ✅ |
| 2 | Basic Block Analysis & Control Flow Graph (CFG) | ✅ |
| 3 | Loop Unrolling (loop kecil dengan iterasi diketahui) | ✅ |
| 4 | Register Allocation — Linear Scan (bukan asal urut) | ✅ |
| 5 | Warning System (unused var, kondisi statis, infinite loop, bagi nol) | ✅ |

*(Tahap 1 — kolom error, dead code elimination, propagasi agresif, scope, saran spesifik — tetap dipertahankan dari v3.0)*

---

## Konsep Pipeline Lengkap (v4.0)

```
Kode Nusantara (input)
       ↓
  [Fase 1] Analisis Leksikal     (baris + kolom per-token)
       ↓
  [Fase 2] Analisis Sintaksis    → AST
       ↓
  [Fase 3] Analisis Semantik     (Scope, Multiple Error Detection)
       ↓                          Tabel Simbol & Penangan Galat
  Sistem Peringatan               (warning: unused var, infinite loop, dll)
       ↓
  [Fase 4] Kode Antara            (Three-Address Code + Loop Unrolling)
       ↓
  [Fase 5] Pengoptimal Kode       (Strength Reduction → Constant Folding
       ↓                           → Propagasi Agresif → Dead Code Elim.)
  Basic Block & Control Flow Graph (deteksi struktur loop via back-edge)
       ↓
  Alokasi Register (Linear Scan)   (register dipakai ulang, spill ke MEM)
       ↓
  [Fase 6] Kode Akhir              (Assembly Nusantara + Eksekusi)
       ↓
 Output ">> ..." (bersih, tanpa tanda kutip, tanpa sintaks Python)
```

---

## Struktur File

```
kompiler_nusantara/
├── main.py                      ← Mode terminal (jalankan ini untuk versi teks)
├── gui_aplikasi.py              ← 🆕 Mode Aplikasi Desktop (GUI, jalankan ini untuk versi jendela)
├── requirements.txt             ← 🆕 Daftar library yang dibutuhkan GUI
├── PANDUAN_EXE.md               ← 🆕 Panduan build jadi file .exe (Windows)
├── analis_leksikal.py           ← Fase 1: baris + kolom per-token
├── analis_sintaksis.py          ← Fase 2: galat dengan kolom + cuplikan
├── analis_semantik.py           ← Fase 3: scope-aware, multi-error, saran
├── tabel_simbol.py              ← Tabel Simbol dengan stack scope
├── penangan_galat.py            ← Error Handler: pointer '^', saran, multi-galat
├── sistem_peringatan.py         ← Warning System (4 jenis deteksi)
├── pembangkit_kode_antara.py    ← Fase 4: Kode Antara + Loop Unrolling
├── pembongkar_loop.py           ← Loop Unrolling (deteksi pola aman)
├── pengoptimal_kode.py          ← Fase 5: Strength Reduction + optimasi lain
├── graf_alir_kontrol.py         ← Basic Block & Control Flow Graph
├── alokasi_register.py         ← Register Allocation (Linear Scan)
├── pembangkit_kode_akhir.py     ← Fase 6: Assembly Nusantara (register nyata)
└── contoh.nusa                  ← Program contoh Bahasa Nusantara
```

> `gui_aplikasi.py` melakukan `import main as kompiler_core` lalu memanggil
> langsung `kompiler_core.kompilasi(...)` — artinya GUI dan mode terminal
> berbagi **kode compiler yang sama persis**, tidak ada logic yang digandakan
> atau berbeda antara kedua mode.

---

## Cara Menjalankan di VSCode

### Mode Aplikasi Desktop (GUI) — direkomendasikan untuk demo ke dosen
```
cd kompiler_nusantara
pip install -r requirements.txt
python gui_aplikasi.py
```
Jendela aplikasi akan terbuka. Pilih program dari dropdown, klik
**JALANKAN KOMPILASI**, lalu klik **Unduh Hasil (.txt)** untuk menyimpan
hasilnya sebagai file.

### Mode Terminal (teks biasa)
```
cd kompiler_nusantara
python main.py              # mode menu interaktif (14 contoh + tulis sendiri)
python main.py contoh.nusa  # langsung jalankan file
```

### Membuat file `.exe` (Windows)
Lihat **`PANDUAN_EXE.md`** untuk langkah lengkap menggunakan PyInstaller.

---

## 🆕 Fitur Baru v4.0 (Tahap 2)

### 1. Strength Reduction
Operasi aljabar yang hasilnya pasti tanpa perlu dihitung, langsung disederhanakan:
```
x KALI 1   → x      (instruksi KALI dihilangkan)
x TAMBAH 0 → x
x KALI 0   → 0
x BAGI 1   → x
```
**Menu 10** mendemonstrasikan ini secara langsung.

### 2. Basic Block Analysis & Control Flow Graph (CFG)
Kode Antara kini dipecah menjadi Basic Block (barisan instruksi tanpa
percabangan internal), lalu dihubungkan menjadi graf (CFG). Loop terdeteksi
otomatis lewat **back-edge** (blok yang melompat balik ke blok sebelumnya):
```
[B0] → [L1] → [B2] → [L1]   (back-edge: B2 → L1, artinya ini loop)
       ↓
      [L2]
```
Tampil otomatis di setiap kompilasi pada bagian "ANALISIS BASIC BLOCK & CFG".

### 3. Loop Unrolling
Loop `SELAMA` dengan pola sederhana dan iterasi yang **diketahui pasti**
di waktu kompilasi (counter mulai dari literal, dibandingkan dengan
literal, naik dengan langkah literal) dibongkar menjadi instruksi
berurutan tanpa label/lompatan:

**Sebelum (loop biasa):**
```
hitungan = 1
L1:
  tmp1 = hitungan <= 5
  JIKA_TIDAK tmp1 LOMPAT L2
  CETAK hitungan
  hitungan = hitungan + 1
  LOMPAT L1
L2:
```

**Sesudah Loop Unrolling (Menu 11):**
```
hitungan = 1
CETAK 1
CETAK 2
CETAK 3
CETAK 4
CETAK 5
```
Tidak ada lagi overhead pengecekan kondisi & lompatan di setiap iterasi.

**Catatan keamanan:** loop dengan pola kompleks (seperti faktorial, yang
punya 2 variabel bermutasi) **sengaja tidak dibongkar** — pendekatan ini
konservatif: lebih baik tidak mengoptimasi daripada salah optimasi.

### 4. Register Allocation — Linear Scan (Bukan Asal Urut)
Sebelumnya Assembly memberi register baru untuk SETIAP operasi tanpa
strategi. Sekarang menggunakan **Linear Scan Register Allocation**:
hanya 4 register (R0-R3) yang tersedia, dipakai ulang berdasarkan
**live range** (rentang hidup) tiap variabel. Jika register tidak cukup,
variabel di-**spill ke memori** — sama seperti compiler sungguhan.

Contoh dari faktorial (Menu 4):
```
[Linear Scan] 'angka' dialokasikan ke R0 (hidup #0-#0)
[Linear Scan] Register R0 dibebaskan setelah 'angka' tidak dipakai lagi
[Linear Scan] 'tmp2' dialokasikan ke R0   ← R0 DIPAKAI ULANG!
```
Assembly hasilnya:
```
MUAT   R0, 5      ; angka
MUAT   R1, 1      ; hasil
MUAT   R2, 1      ; pencacah
...
MUL    R1, R2 -> R0  ; tmp2   ← R0 dipakai ulang dari 'angka'
```

### 5. Warning System
Empat jenis peringatan, tidak menghentikan kompilasi seperti galat:

| Peringatan | Contoh Deteksi |
|---|---|
| Variabel tak terpakai | `BUAT y SAMA_DENGAN 20` tapi `y` tak pernah dibaca |
| Kondisi statis | `JIKA (5 LEBIH_DARI 3)` — selalu BENAR, kode mati di cabang lain |
| Potensi bagi nol | `a BAGI 0` terdeteksi dari literal |
| Potensi infinite loop | Variabel kondisi `SELAMA` tak pernah diubah di badan loop |

**Menu 12** & **Menu 13** mendemonstrasikan ini. **Menu 14** khusus untuk
skenario infinite loop — sengaja **tidak dieksekusi penuh** (hanya
ditunjukkan peringatannya) supaya terminal tidak macet.

---

## Daftar Lengkap Menu Demo

| Menu | Tujuan |
|---|---|
| 1 | Aritmetika dasar |
| 2 | Percabangan JIKA/JIKA_TIDAK |
| 3 | Perulangan SELAMA |
| 4 | Faktorial (loop kompleks, tidak di-unroll, register reuse terlihat jelas) |
| 5 | Propagasi Konstanta agresif (x,y,hasil → 79) |
| 6 | Galat semantik: teks + angka |
| 7 | Galat semantik: variabel belum dideklarasikan |
| 8 | Multiple Error Detection (3 galat sekaligus) |
| 9 | Scope: variabel blok JIKA tidak terlihat di luar |
| 10 | 🆕 Strength Reduction |
| 11 | 🆕 Loop Unrolling |
| 12 | 🆕 Warning: variabel tak terpakai + kondisi statis |
| 13 | 🆕 Warning: potensi bagi nol (lalu galat runtime asli) |
| 14 | 🆕 Warning: potensi infinite loop (eksekusi dilewati) |
| 0 | Tulis kode sendiri |

---

## Output Bersih (Tetap Dipertahankan)

```
>> Selamat, kamu LULUS!     ← tanpa tanda kutip
>> 79
```

Murni dieksekusi oleh Mesin Virtual internal — tidak bergantung pada
sintaks bahasa pemrograman lain maupun localhost.

---

Dibuat dengan Python sebagai **mesin kompiler** — bukan sebagai bahasa output. 🇮🇩
