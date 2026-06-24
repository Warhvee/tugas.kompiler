# 📦 PANDUAN MEMBUAT FILE .EXE — KOMPILER NUSANTARA

File `.exe` **hanya bisa dibuat di komputer Windows** menggunakan tool
bernama **PyInstaller**. Ikuti langkah-langkah ini di laptop/PC Windows kamu.

---

## Langkah 1 — Pastikan Python sudah terinstall

Buka Command Prompt (CMD), ketik:
```
python --version
```
Kalau belum ada, download dulu dari **python.org** (pilih versi 3.10 ke atas).

---

## Langkah 2 — Install library yang dibutuhkan

Buka CMD di folder `kompiler_nusantara`, lalu jalankan:
```
pip install customtkinter pyinstaller
```

Tunggu sampai selesai (biasanya 1-2 menit).

---

## Langkah 3 — Tes dulu aplikasinya jalan normal

Sebelum dijadikan `.exe`, pastikan aplikasinya bisa jalan dulu dengan command biasa:
```
python gui_aplikasi.py
```
Kalau jendela aplikasi Kompiler Nusantara muncul dengan benar, lanjut ke langkah berikutnya.

---

## Langkah 4 — Build jadi file .exe

Di folder yang sama (folder `kompiler_nusantara`), jalankan:

```
pyinstaller --onefile --windowed --name="KompilerNusantara" --icon=NONE gui_aplikasi.py
```

Penjelasan setiap opsi:
| Opsi | Fungsi |
|---|---|
| `--onefile` | Menggabungkan semuanya jadi **satu file .exe** saja |
| `--windowed` | Tidak akan membuka jendela hitam (CMD) di belakang aplikasi |
| `--name="KompilerNusantara"` | Nama file exe yang dihasilkan |

Proses ini akan memakan waktu **2-5 menit**. Tunggu sampai muncul tulisan:
```
completed successfully.
```

---

## Langkah 5 — Ambil file .exe yang sudah jadi

Setelah selesai, PyInstaller otomatis membuat beberapa folder baru:
```
kompiler_nusantara/
├── build/          ← folder sementara, boleh diabaikan/dihapus
├── dist/           ← 🎯 FILE .EXE ADA DI SINI
│   └── KompilerNusantara.exe
└── KompilerNusantara.spec
```

File `.exe` yang sudah jadi ada di:
```
dist\KompilerNusantara.exe
```

Klik dua kali file ini — aplikasi Kompiler Nusantara akan terbuka sebagai
jendela desktop, **tanpa perlu Python terinstall lagi** di komputer lain
yang menjalankannya.

---

## ⚠️ Hal-hal yang perlu diperhatikan

1. **Antivirus kadang mendeteksi file PyInstaller sebagai mencurigakan**
   (ini "false positive" yang umum terjadi, bukan virus sungguhan). Kalau
   muncul peringatan, klik "Allow" / "Izinkan".

2. **Ukuran file .exe akan cukup besar** (sekitar 20-40 MB), karena seluruh
   Python dan library-nya ikut dibungkus ke dalam satu file.

3. **File .exe hanya bisa dijalankan di Windows** (tidak bisa di Mac/Linux),
   karena format `.exe` adalah format khusus Windows.

4. **Setiap kali kamu mengubah kode** (`gui_aplikasi.py`, `main.py`, dll),
   kamu harus ULANGI langkah 4 (build ulang) supaya file `.exe` ikut terupdate.

5. Kalau ingin file `.exe` punya ikon sendiri, siapkan file `.ico`, lalu ganti
   `--icon=NONE` menjadi `--icon=nama_file.ico`.

---

## Troubleshooting (kalau ada masalah)

**Error: "pyinstaller tidak dikenali sebagai command"**
→ Coba tutup CMD, buka lagi, lalu ulangi `pip install pyinstaller`.

**Error: "ModuleNotFoundError: No module named 'customtkinter'" saat .exe dijalankan**
→ Tambahkan opsi `--hidden-import=customtkinter` ke command build:
```
pyinstaller --onefile --windowed --name="KompilerNusantara" --hidden-import=customtkinter gui_aplikasi.py
```

**Aplikasi .exe terbuka lalu langsung tertutup tanpa pesan apa pun**
→ Build ulang TANPA opsi `--windowed` dulu untuk melihat pesan error di jendela hitam:
```
pyinstaller --onefile --name="KompilerNusantara" gui_aplikasi.py
```
Jalankan exe-nya, baca error yang muncul, perbaiki, baru build ulang dengan `--windowed`.

---

Selamat mencoba! 🇮🇩
