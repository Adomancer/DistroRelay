# DistroRelay

Clean Linux off a dual-boot laptop, from Windows. Made for people who keep switching distros.

You deleted the Linux partition, but GRUB still shows up every time the laptop starts? That's because deleting a
partition doesn't remove its bootloader. The folder is still on the EFI System Partition, the entry is still registered
in the firmware, and sometimes `/boot` is left behind too. DistroRelay finds those leftovers, shows you the evidence, and
removes the ones you pick.

![DistroRelay dashboard, with Fedora still first in the boot order](docs/gambar/dashboard.png)

Once things are clean, it can also help you move to the next distro: download the ISO, free up disk space, and reinstall
your apps and dotfiles.

The app itself is in Indonesian, so the words you type to confirm something are Indonesian too. They're explained below.

## Read this first

DistroRelay is a pre-release. Opening the dashboard, scanning, and viewing a plan are safe because they don't change
anything. Only `uninstall`, `restore`, and `shrink-c` modify the disk, and you should try all three in a VM first.

Cleaning up leftovers has been tested in a VM, but with simulated Linux leftovers. Removing a complete Linux install that
still boots has not been tested yet. The full record, including what hasn't passed, is in
[tests/vm/SCENARIOS.md](tests/vm/SCENARIOS.md) (Indonesian).

Before you remove anything, prepare a Windows installation USB and read the [recovery guide](docs/RECOVERY.md)
(Indonesian).

## Install

You need Windows 11 on a GPT/UEFI disk. Download `distrorelay.exe` from the
[Releases page](https://github.com/Adomancer/DistroRelay/releases), then open PowerShell in the download folder:

```powershell
Get-FileHash .\distrorelay.exe    # compare with distrorelay.exe.sha256
.\distrorelay.exe
```

Windows will ask for Administrator rights, because boot entries and the ESP can't be read without them. SmartScreen may
complain as well, since the `.exe` isn't signed.

The screenshots come from the latest code on `main`, so they may look a little different from the last release. To run
from source, see the [development notes](docs/PENGEMBANGAN.md).

## Removing Linux leftovers

Press `u` on the dashboard. There are six steps, and nothing on the system changes until the last one:

1. Say whether this is a VM or a real laptop.
2. Check what you want to remove. Nothing is checked for you.
3. DistroRelay checks the state of Windows and the disk.
4. Boot data is backed up to an external drive, then read back to make sure it's intact.
5. Read the plan, then type `HAPUS` ("delete"). If a partition is being removed, you also have to type its ID.
6. The removal runs and the result is checked.

![Choosing what to remove, with the list of steps on the left](docs/gambar/pilih.png)

The order is designed to keep Windows bootable even if the process stops halfway. Windows is moved to the top of the boot
order first, and only then are the Linux entries, folders, and partitions removed. Removed the wrong thing? Press `p` on
the dashboard to restore it from the backup.

The backup only contains boot data and partition locations, not what's inside the partitions. Save your Linux documents
and photos yourself. A deleted partition can only be restored while its space is still unused.

## Moving to a new distro

Run these from PowerShell:

```powershell
.\distrorelay.exe iso download fedora     # download the ISO, check its GPG signature and SHA256
.\distrorelay.exe iso copy fedora         # copy it to a Ventoy USB
.\distrorelay.exe shrink-c --size 60      # free 60 GB from C: (modifies the partition)
.\distrorelay.exe profile init            # create a list of apps and dotfiles, then edit it
.\distrorelay.exe kit export --drive E    # save it to a flash drive
```

After installing the new distro, open the `DistroRelay/kit` folder on that flash drive:

```sh
sh bootstrap.sh setup --dry-run    # see what would be installed
sh bootstrap.sh setup
```

The kit works on the Fedora, Arch, and Debian/Ubuntu families. Supported ISOs are Fedora, Arch, Ubuntu LTS, and Linux Mint.

## Documentation

These are in Indonesian for now:

- [Command guide](docs/PANDUAN.md): every command and its limits
- [Recovery guide](docs/RECOVERY.md): what to do when Windows won't boot
- [Development notes](docs/PENGEMBANGAN.md): running from source, tests, code structure, and releasing
- [Test record](tests/vm/SCENARIOS.md): what has and hasn't been tried in a VM and on a laptop

## License

[GPL-3.0](LICENSE). You can use, change, and share DistroRelay, but if you distribute a modified version, it has to stay
under the same license with its source available. It comes with no warranty.
