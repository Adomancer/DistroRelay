# Catatan pengembangan

## Menjalankan dari source

Di Windows, dengan Python 3.11 ke atas:

```powershell
python -m venv .venv
.venv\Scripts\python.exe -m pip install -e ".[dev]"
.venv\Scripts\python.exe -m distrorelay
```

Bagian Windows menolak jalan di Linux, tapi TUI-nya bisa dicoba di OS apa pun dengan laptop simulasi. Semua datanya
palsu, jadi boleh dijalankan sampai selesai:

```sh
uv run --no-project --with textual --with pytest python tests/demo_tui.py
```

## Test

```sh
python -m pytest
```

Test tidak menyentuh sistem. Perintah dijawab `FakeRunner`, ESP diganti folder sementara, dan NVRAM serta header
filesystem dibuat sintetis. `tests/fixtures/disks_laptop.json` berasal dari laptop asli dengan nomor seri disamarkan.

Yang tidak bisa diuji begitu dicatat di [SCENARIOS.md](../tests/vm/SCENARIOS.md). Kalau jalur penghapusan berubah, skenario
VM yang terkait harus diulang.

## Status

| Bagian | Sudah | Belum |
|---|---|---|
| Scan | lolos di laptop asli dan VM | |
| Backup dan dry-run | lolos di VM | |
| Uninstall dan pemulihan EFI | lolos di VM dengan sisa Linux palsu | Linux yang masih utuh (skenario 1, 5, 6, 9) |
| Hapus dan pulihkan partisi | lolos di VM (M3-1 sampai M3-6) | Linux yang masih utuh |
| TUI | lolos di VM dengan tampilan lama | tampilan baru di terminal Windows (N-1, N-2) |
| Linux kit | `setup` di container Fedora 44, Arch, Ubuntu 22.04 | aplikasi Flatpak, file sensitif ke USB, install sungguhan |
| ISO | unduh dan verifikasi Arch | salin ke Ventoy dan boot dari USB |
| Shrink C: | lolos di VM | |
| Rilis `.exe` | v0.7.0 sampai v0.7.2 | |

Kode M0 sampai M7 di SCENARIOS.md adalah milestone: M0 fondasi, M1 scan, M2 uninstall EFI, M3 partisi, M4 dan M5 Linux
kit, M6 ISO dan shrink, M7 rilis `.exe`.

## Cara scan bekerja

| Data | Sumber | Admin |
|---|---|---|
| Disk dan partisi | `Get-Disk`, `Get-Partition` | tidak |
| Filesystem Linux | 128 KiB pertama partisi dari `\\.\PhysicalDriveN`, dibuka `rb` | ya |
| Entri boot | `bcdedit /enum firmware /v` dan NVRAM lewat `GetFirmwareEnvironmentVariableW` | ya |
| Isi ESP | `mountvol X: /S`, daftar file dan SHA256, lalu `mountvol X: /D` | ya |
| BitLocker | WMI `Win32_EncryptableVolume` | ya |

## Aturan yang dijaga

- Scan memakai `ReadOnlyRunner`, yang menolak perintah di luar daftar baca. Satu-satunya pengecualian adalah mount ESP
  sementara, yang selalu dilepas lagi.
- Modul NVRAM tidak punya fungsi tulis, dan disk mentah hanya dibuka untuk dibaca.
- Kesimpulan seperti "kemungkinan sisa" harus punya alasan yang ditampilkan. Nama file saja tidak dianggap bukti.
- Semua perubahan sistem lewat `UninstallFlow` dan `RestoreFlow` di `windows/workflow.py`. CLI dan TUI hanya bertanya dan
  menampilkan.
- `Remove-Partition` hanya boleh dipanggil oleh script yang persis sama dengan yang ada di rencana.
- Gerbang sebelum uninstall membandingkan layout disk Windows dan disk yang partisinya dihapus saja, jadi flashdisk lain
  boleh dicolok atau dicabut.
- Linux kit hanya memakai pustaka bawaan Python 3.8, karena dijalankan di distro yang baru dipasang.
- UUID partisi dari backup Linux hanya dipakai sebagai catatan di layar uninstall. Pernyataan `DATA SUDAH DIBACKUP` tetap
  diminta.

Verifikasi ISO: `gpgv` mengecek tanda tangan dengan keyring di `windows/iso/keys/`, dan fingerprint kunci utamanya harus
ada di daftar yang ditulis di kode tiap distro. Fedora memakai `CHECKSUM`, Ubuntu `SHA256SUMS.gpg`, Mint
`sha256sum.txt.gpg`, dan Arch tanda tangan langsung di ISO-nya (`.iso.sig`).

## Struktur

```
src/distrorelay/
  __main__.py       logging, elevasi admin, pilih perintah
  cli/              satu modul per perintah
  tui/              dashboard, wizard, Pulihkan, journal (Textual)
  render.py         tampilan yang dipakai CLI dan TUI
  common/           profil dan peta nama paket, dipakai Windows dan Linux kit
  selftest.py       cek isi paket tanpa mengubah sistem
  windows/
    scanner.py      menjalankan scan: disks, esp, nvram, bootentries, fsprobe, bitlocker
    bootrefs.py     menghubungkan file, entri, dan partisi jadi satu instalasi
    uninstall_plan.py   rencana
    workflow.py     satu-satunya jalan ke perubahan sistem
    execute.py      eksekusi dan gerbangnya
    journal.py, postcheck.py, restore.py, stopping.py
    preflight.py, backup.py, machine.py
    shrink.py, kit_export.py
    iso/            unduh dan verifikasi; satu file per distro di sources/
src/distrorelay_linux/   Linux kit
packaging/               PyInstaller
tests/                   pytest, demo_tui.py, dan catatan uji VM
```

## Membuat rilis

```powershell
.venv\Scripts\python.exe -m pip install -c packaging\constraints.txt -e ".[dev,build]"
.venv\Scripts\python.exe -m PyInstaller packaging\distrorelay.spec --noconfirm
dist\distrorelay.exe selftest
```

Untuk rilis di GitHub, perbarui versi dan [release-notes.md](release-notes.md), lalu push tag:

```sh
git tag v0.8.0 && git push origin v0.8.0
```

[Workflow-nya](../.github/workflows/release.yml) menjalankan test, build, dan `selftest` di Windows, lalu membuat rilis
draft. Rilis baru terlihat publik setelah ditekan Publish. Untuk mencoba tanpa merilis, jalankan workflow itu manual dari
tab Actions.

`.exe` sengaja tidak memakai `--uac-admin`. Kalau dipakai, perintah yang tidak butuh admin seperti `iso` dan `profile` ikut
membuka jendela UAC baru yang langsung tertutup. Kode Linux kit disertakan sebagai file `.py` biasa karena `kit export`
menyalin sumbernya; `tests/test_release.py` memastikan tidak ada yang tertinggal.
