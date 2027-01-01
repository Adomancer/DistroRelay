# DistroRelay

Alat untuk bersih-bersih Linux dari Windows, buat yang laptopnya dual-boot dan suka gonta-ganti distro.

Partisi Linux sudah dihapus, tapi GRUB masih muncul tiap laptop dinyalakan? Itu karena menghapus partisi tidak ikut
menghapus bootloader-nya. Foldernya masih ada di EFI System Partition, entrinya masih terdaftar di firmware, dan kadang
`/boot` juga tertinggal. DistroRelay mencari semua sisa itu, menunjukkan buktinya, lalu menghapus yang kamu pilih.

![Dashboard DistroRelay: Fedora masih di urutan boot pertama](docs/gambar/dashboard.png)

Sesudah bersih, DistroRelay juga bisa membantu pindah ke distro berikutnya: mengunduh ISO, menyediakan ruang kosong, dan
memasang ulang aplikasi beserta dotfiles kamu.

## Baca ini dulu

DistroRelay masih pre-release. Membuka dashboard, scan, dan melihat rencana itu aman karena tidak mengubah apa pun. Yang
mengubah disk hanya `uninstall`, `restore`, dan `shrink-c`, dan ketiganya sebaiknya dicoba di VM dulu.

Membersihkan sisa Linux sudah diuji di VM, tapi dengan sisa Linux buatan. Menghapus Linux yang masih utuh dan masih bisa
boot belum diuji. Catatan lengkapnya, termasuk yang belum lolos, ada di [tests/vm/SCENARIOS.md](tests/vm/SCENARIOS.md).

Siapkan juga USB instalasi Windows dan baca [prosedur darurat](docs/RECOVERY.md) sebelum menghapus apa pun.

## Pasang

Butuh Windows 11 dengan disk GPT/UEFI. Unduh `distrorelay.exe` dari
[halaman Releases](https://github.com/Adomancer/DistroRelay/releases), lalu buka PowerShell di folder unduhannya:

```powershell
Get-FileHash .\distrorelay.exe    # cocokkan dengan isi distrorelay.exe.sha256
.\distrorelay.exe
```

Windows akan meminta izin Administrator, karena tanpa itu entri boot dan isi ESP tidak bisa dibaca. SmartScreen mungkin
juga protes karena `.exe`-nya belum ditandatangani.

Tampilan di gambar berasal dari kode terbaru di `main`, jadi bisa sedikit berbeda dari rilis terakhir. Untuk menjalankan
dari source, lihat [docs/PENGEMBANGAN.md](docs/PENGEMBANGAN.md).

## Menghapus sisa Linux

Di dashboard, tekan `u`. Ada enam langkah, dan sistem baru diubah di langkah terakhir:

1. Jawab apakah ini VM atau laptop asli.
2. Centang yang mau dihapus. Tidak ada yang dicentang otomatis.
3. DistroRelay mengecek kondisi Windows dan disk.
4. Data boot dibackup ke drive eksternal, lalu dibaca ulang untuk memastikan isinya benar.
5. Baca rencananya, lalu ketik `HAPUS`. Kalau ada partisi yang ikut dihapus, ID-nya juga harus diketik.
6. Penghapusan dijalankan dan hasilnya diperiksa.

![Memilih yang mau dihapus, dengan daftar langkah di kiri](docs/gambar/pilih.png)

Urutannya dibuat supaya Windows tetap bisa boot walau prosesnya terhenti di tengah. Windows dijadikan urutan boot pertama
dulu, baru entri, folder, dan partisi Linux dihapus. Salah hapus? Tekan `p` di dashboard untuk memulihkan dari backup.

Backup itu hanya berisi data boot dan letak partisi, bukan isi partisinya. Dokumen dan foto di Linux harus kamu simpan
sendiri, dan partisi yang dihapus hanya bisa dipulihkan selama ruangnya belum dipakai lagi.

## Pindah ke distro baru

Semua ini dijalankan dari PowerShell:

```powershell
.\distrorelay.exe iso download fedora     # unduh ISO, cek tanda tangan GPG dan SHA256
.\distrorelay.exe iso copy fedora         # salin ke USB Ventoy
.\distrorelay.exe shrink-c --size 60      # kosongkan 60 GB dari C: (mengubah partisi)
.\distrorelay.exe profile init            # buat daftar aplikasi dan dotfiles, lalu edit
.\distrorelay.exe kit export --drive E    # simpan ke flashdisk
```

Setelah distro barunya terpasang, buka folder `DistroRelay/kit` di flashdisk tadi:

```sh
sh bootstrap.sh setup --dry-run    # lihat dulu apa yang akan dipasang
sh bootstrap.sh setup
```

Kit ini jalan di keluarga Fedora, Arch, dan Debian/Ubuntu. ISO yang didukung: Fedora, Arch, Ubuntu LTS, dan Linux Mint.

## Dokumentasi

- [Panduan perintah](docs/PANDUAN.md): semua perintah beserta batasannya
- [Prosedur darurat](docs/RECOVERY.md): kalau Windows tidak bisa boot
- [Catatan pengembangan](docs/PENGEMBANGAN.md): menjalankan dari source, test, struktur kode, dan cara merilis
- [Catatan uji](tests/vm/SCENARIOS.md): apa saja yang sudah dan belum dicoba di VM dan laptop
