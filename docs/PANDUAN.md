# Panduan perintah

Contoh di sini memakai `.\distrorelay.exe`. Kalau menjalankan dari source, ganti dengan
`.venv\Scripts\python.exe -m distrorelay`. Tambahkan `--help` di perintah mana pun untuk melihat semua opsinya.

- [Dashboard](#dashboard)
- [Melihat tanpa mengubah](#melihat-tanpa-mengubah)
- [Backup](#backup)
- [Menghapus](#menghapus)
- [Memulihkan](#memulihkan)
- [Journal](#journal)
- [Mengecilkan C:](#mengecilkan-c)
- [Mengunduh ISO](#mengunduh-iso)
- [Linux kit](#linux-kit)

## Dashboard

`.\distrorelay.exe` tanpa perintah membuka dashboard. Menu ada di kiri, isinya di kanan.

| Tombol | Fungsi |
|---|---|
| Panah, Enter, Esc | pindah, buka, kembali ke menu |
| `1` sampai `5` | Ringkasan, Partisi, Entri boot, Isi ESP, Info |
| `u` | Hapus Linux |
| `p` | Pulihkan dari backup |
| `j` | Journal |
| `r` | scan ulang |
| `s` | simpan laporan JSON ke `%LOCALAPPDATA%\DistroRelay\reports\` |
| `F1` | bantuan |
| `q` | keluar |

Di layar Hapus Linux dan Pulihkan, Spasi untuk mencentang dan `Ctrl+N` untuk lanjut. Kalau tombol Lanjut belum aktif,
alasannya tertulis di sebelahnya. Log disimpan di `%LOCALAPPDATA%\DistroRelay\logs\`.

## Melihat tanpa mengubah

```powershell
.\distrorelay.exe scan                                       # ringkasan di terminal
.\distrorelay.exe scan --json laporan.scan.json              # simpan laporan lengkap
.\distrorelay.exe --no-elevate scan                          # tanpa admin, hanya daftar partisi
.\distrorelay.exe plan                                       # apa saja yang bisa dihapus
.\distrorelay.exe plan --select efi:fedora --select efi:arch # urutan dan perintah persisnya
```

Nomor seri disk dan identitas perangkat di laporan sudah disamarkan. Nama file di ESP tidak, dan file bawaan pabrik
kadang memuat nomor seri laptop di namanya. Periksa dulu sebelum laporannya dibagikan.

## Backup

```powershell
.\distrorelay.exe backup --drive E             # ke C: dan drive eksternal
.\distrorelay.exe backup --local-only          # hanya di C:, tidak bisa dipakai untuk uninstall
.\distrorelay.exe verify-backup E:\DistroRelay\backups\<id>
```

Drive eksternal berarti disk fisik selain SSD Windows, misalnya flashdisk atau HDD. Cabut lewat Safely Remove.

Yang dibackup adalah isi ESP, BCD, entri firmware, NVRAM, dan metadata partisi. Isi partisi Linux tidak ikut. Backup yang
gagal diverifikasi saat dibuat tidak bisa dipakai untuk uninstall.

## Menghapus

Ini mengubah disk. Coba di VM dulu.

```powershell
# Satu instalasi beserta partisinya
.\distrorelay.exe uninstall --select efi:fedora --backup <id>

# Hanya bagian EFI-nya, partisi dibiarkan. Nama komponennya terlihat di `plan`
.\distrorelay.exe uninstall --select EFI\fedora --select nv:0003 --backup <id>

# Sekalian memperluas C: ke ruang bekasnya
.\distrorelay.exe uninstall --select efi:fedora --extend-c --backup <id>
```

Sebelum jalan, DistroRelay memverifikasi ulang backup dan memastikan ESP, entri boot, dan layout disk tidak berubah sejak
backup dibuat. Setelah itu kamu harus mengetik:

- ID partisi yang akan dihapus, misalnya `disk0-p5`
- `DATA SUDAH DIBACKUP`, kalau partisinya mungkin berisi data (root, home, dan sejenisnya)
- `HAPUS`

Di laptop asli, kamu juga diminta menyatakan bahwa uji di VM sudah lolos dan prosedur darurat sudah pernah dilatih. Mode
VM hanya berlaku kalau komputernya memang terdeteksi sebagai VM.

Urutan kerjanya:

1. Windows Boot Manager dijadikan urutan pertama.
2. `EFI\Boot\bootx64.efi` dikembalikan ke milik Windows, setelah tanda tangan Microsoft-nya dicek.
3. Entri boot Linux dihapus.
4. Folder Linux di ESP dihapus.
5. Partisi dihapus, setelah layout disk dicek sekali lagi.
6. C: diperluas, kalau diminta.

`Ctrl+C` menghentikan proses setelah langkah yang sedang jalan selesai. Opsi `--extend-c` hanya bisa kalau partisinya
tepat sesudah C:, dan setelah itu partisinya tidak bisa dipulihkan. Tanpa opsi itu, ruangnya dibiarkan kosong.

## Memulihkan

```powershell
.\distrorelay.exe restore --backup <id> --partition disk0-p5 --esp-item EFI\fedora --boot-entry Fedora
```

Pilih salah satu atau semuanya. Partisi hanya bisa dikembalikan selama ruangnya belum dipakai. File yang sudah ada
dengan isi berbeda tidak ditimpa, dan file milik Windows tidak disentuh. Kalau yang rusak adalah boot Windows, ikuti
[prosedur darurat](RECOVERY.md).

## Journal

```powershell
.\distrorelay.exe journal                                # semua sesi, termasuk yang terputus
.\distrorelay.exe journal --tuntaskan 20261022-101500    # tandai sudah ditangani, ketik TUNTAS
```

Selama ada sesi yang belum tuntas, uninstall berikutnya meminta kamu mengetik `LANJUT`. Sesi otomatis dianggap tuntas
kalau semua yang terhapus sudah dipulihkan, atau kalau uninstall berikutnya berhasil menghapus sisanya.

## Mengecilkan C:

Ini mengubah disk. Coba di VM dulu.

```powershell
.\distrorelay.exe shrink-c              # info: ukuran, ruang kosong, batas maksimal
.\distrorelay.exe shrink-c --size 60    # bebaskan 60 GB, ketik KECILKAN
```

Hasilnya sama dengan Shrink Volume di Disk Management. Ditolak kalau melewati batas dari Windows atau kalau C: jadi
tersisa kurang dari 20 GB. Ruang kosongnya muncul tepat sesudah C: dan bisa langsung dipakai installer Linux.

## Mengunduh ISO

Tidak butuh admin, tapi butuh `gpgv`. Pasang lewat `winget install GnuPG.GnuPG`, atau pakai yang ikut Git for Windows.

```powershell
.\distrorelay.exe iso check                         # versi terbaru dibanding isi USB Ventoy
.\distrorelay.exe iso download fedora
.\distrorelay.exe iso download mint --edition xfce
.\distrorelay.exe iso verify fedora                 # cek ulang tanpa internet
.\distrorelay.exe iso copy fedora                   # salin ke USB Ventoy
.\distrorelay.exe iso keys                          # kunci GPG yang dipakai
```

Pilihan distronya `fedora`, `arch`, `ubuntu`, dan `mint`. Unduhan yang terhenti bisa dilanjutkan dengan perintah yang sama.

ISO hanya bisa disalin kalau tanda tangan GPG dan SHA256-nya cocok. Kunci GPG-nya dibawa DistroRelay, bukan diunduh. ISO
yang gagal dicek diberi akhiran `.rejected`. Kunci Fedora berganti tiap rilis, jadi rilis Fedora yang lebih baru dari
DistroRelay bisa ditolak sampai DistroRelay diperbarui.

Setelah disalin, file di USB dibaca ulang. ISO lama tidak dihapus, file berbeda dengan nama sama tidak ditimpa, dan USB
FAT32 ditolak untuk ISO di atas 4 GB. Unduhan ada di `%LOCALAPPDATA%\DistroRelay\iso\`.

## Linux kit

Kit memasang ulang aplikasi dan dotfiles di distro baru, berdasarkan profil yang kamu tulis di Windows.

### Menyiapkan di Windows

```powershell
.\distrorelay.exe profile init                  # buat %LOCALAPPDATA%\DistroRelay\profile.toml, lalu edit
.\distrorelay.exe profile show                  # cek profil dan nama paketnya di tiap distro
.\distrorelay.exe kit export --drive E          # ke flashdisk; tambah --ntfs untuk C:\DistroRelay\kit
.\distrorelay.exe fast-startup --off            # perlu kalau Linux harus menulis ke partisi Windows
```

Nama paket di profil cukup ditulis sekali. Terjemahannya untuk tiap distro ada di
[`packages.toml`](../src/distrorelay/common/data/packages.toml) dan bisa ditimpa lewat
`%LOCALAPPDATA%\DistroRelay\packages.toml`.

### Memasang di Linux

Jalankan dari folder kit, tanpa `sudo`. Kit meminta `sudo` sendiri saat memasang paket.

```sh
sh bootstrap.sh info               # distro yang terdeteksi dan isi kit
sh bootstrap.sh setup --dry-run    # rencana saja
sh bootstrap.sh setup
```

Yang didukung adalah keluarga Fedora, Arch, dan Debian/Ubuntu, termasuk turunannya seperti Nobara, EndeavourOS, dan Mint.
Butuh Python 3.8 ke atas; kalau belum ada, `bootstrap.sh` memasangnya.

`setup` tidak menghapus apa pun, tapi di Arch ia menjalankan `pacman -Syu`, jadi seluruh sistem ikut di-upgrade. Kalau ada paket yang gagal, paket lain tetap dipasang dan yang gagal disebut di laporan.
Dotfiles yang sudah ada di-rename, bukan ditimpa. Paket AUR dipasang lewat `paru`, setelah kamu setuju.

Kit mengecek hash file-nya sendiri. Itu cukup untuk mendeteksi flashdisk yang rusak, tapi bukan bukti bahwa isinya tidak
diubah orang. Pakai kit dari flashdisk milikmu saja.

### Membawa aplikasi dan dotfiles dari distro lama

```sh
sh bootstrap.sh backup                                # pilih paket yang mau dibawa
sh bootstrap.sh backup --yes                          # bawa semuanya
sh bootstrap.sh backups                               # daftar backup dan hasil pengecekannya
sh bootstrap.sh setup --backup latest|none|FOLDER     # default: backup terbaru yang utuh
```

```powershell
.\distrorelay.exe profile import E:\DistroRelay\linux-backups\<id>    # gabungkan ke profil di Windows
```

Backup ini hanya berisi daftar paket dan dotfiles. Dokumen, foto, dan kode perlu disimpan dengan alat lain, misalnya
rsync, restic, atau Déjà Dup.

Isi `dotfiles.sensitive` di profil, misalnya `~/.ssh`, selalu dienkripsi dengan gpg dan hanya disimpan di USB. Kalau tidak
ada USB atau `gpg`, file itu tidak dibackup.
