# PearOS

Experimental **PikaOS-based GNOME / Wayland** desktop foundation. GDM is the display manager. There is no KDE or SDDM desktop configuration in the PearOS overlay.

**This remains an experimental desktop foundation.** Version 0.1.3 passed a fresh ISO UEFI/KVM test for 600 seconds with actual animated Plymouth, a stable foreground GNOME/Wayland desktop and all three extensions ACTIVE. A separate normal unmodified ISO boot reached the desktop too. Fresh ISO upload is gated on boot acceptance; installer and hardware acceptance remain separate in [STATUS.md](docs/STATUS.md).

Version **0.1.4 is a compatibility candidate**: its executable environment generator enables the tested SSE4.1 software-renderer fallback only under QEMU without KVM. The same600s diagnostic passed where three hardware controls and a128-bit vector-width control crashed. Fresh0.1.4 ISO acceptance requires both accelerated and TCG VM gates; no0.1.4 image or signed archive is published yet.

## Native packages

| Package | Real contents |
| --- | --- |
| `pearos-archive-keyring` | Dedicated public archive key and Signed-By-scoped APT source |
| `pearos-boot` | Native patched Booster init, reversible diversion of the upstream init, retained-splash handoff before GDM |
| `pearos-branding` | Original SVG wallpaper/logo, background catalogue, animated macOS-inspired Plymouth logo/progress theme |
| `pearos-settings` | GNOME defaults, dconf profile, original Shell panel styling/brand menu |
| `pearos-orbit` | Pinned Orbit extension, compiled schema and Python companion daemon |
| `pearos-dock` | Pinned Dash to Dock, compiled styles/schemas and translations |
| `pearos-desktop` | Explicit dependency **metapackage**, not a desktop application |

GNOME Shell 48–51 is required by the integrated extensions. Native desktop/system integration uses APT; third-party applications use Flatpak. The ISO provisioning recipe includes **WordCraft, GridCraft, DeckCraft and PdfCraft** with locked upstream Linux Flatpak bundles. No fake `pearos-artcraft` package or competing office suite is supplied. Upstream licenses and precise pins are recorded in [upstream.lock.json](upstream.lock.json) and [licenses/](licenses/).

The appearance is an original Tahoe-inspired starting point: bottom dock, left window controls, translucent dark panel and alpine lake artwork. It does not reproduce Apple's assets or Liquid Glass compositor. GTK/libadwaita applications, GNOME Settings and Nautilus are not comprehensively redesigned.

## Build without installing on your computer

Use a disposable Linux build environment with Python 3.12+, Go 1.26.11, patch, Pillow, `dpkg-deb`, `apt-ftparchive`, GnuPG, GLib tools, gettext and sassc already available:

```sh
python3 scripts/build.py
sh scripts/source.sh
python3 -m unittest discover -s tests -v
```

This produces seven packages under `dist/debs/` and complete PearOS/Orbit/Dock/Booster source under `dist/pearos-source.tar.gz`. Tests extract packages, check root safety and corrupt-download rejection, then sign an isolated APT repository, download a real package through APT and reject signature tampering. They never install packages on the current host. CI publishes these outputs as the `pearos-native-foundation` Actions artifact.

```sh
python3 scripts/fetch-artcraft.py  # download and SHA256-check; no installation
python3 scripts/iso.py --out build/prepared-iso  # prepare only
```

The privileged image build refuses local execution. The [Experimental GNOME ISO](.github/workflows/iso.yml) workflow runs on a disposable privileged Actions container. It retains PikaOS repositories, keys, kernel, `pikaos` live user and installer integration. It records actual package/Flatpak/base-container manifests. It fails rather than publishing an incomplete image if upstream availability, dependency resolution, Flatpak installation or desktop-policy checks fail. Secure Boot is not claimed.

## APT publication

[Publish signed APT repository](.github/workflows/apt-pages.yml) is configured with a dedicated persistent signing key and GitHub Pages. See [publication instructions](docs/PUBLISHING.md). Ephemeral CI test keys are **not** production trust roots. The signed overlay at https://aalsabi.github.io/pearos/ has passed independent GPG and isolated APT update/download verification.

PikaOS technical identifiers and upstream attribution are preserved. Broader installer/About branding remains an integration task. See [upstream evidence](docs/upstreams.md) and [design](docs/design.md).

## Boot acceptance before upload

The ISO workflow now refuses to upload an image unless a disposable UEFI VM shows the animated PearOS logo/progress and finishes with an active foreground Wayland user, a stable GNOME Shell process, all three active extensions and a desktop frame. A background Shell behind a greeter, a stale probe, a final black display or any guest segfault fails the gate. See `scripts/boot_acceptance.py` and `tests/test_boot_acceptance.py`.

The observer changes only the EFI command line in a scratch copy to attach a temporary serial probe. It leaves the input ISO, kernel, initrd and root filesystem unchanged, adds no network or writable host share, and uploads only PNG/JSON/log evidence on failure. It does not force a session active to conceal a handoff failure. This is VM acceptance, not a claim of hardware or installer certification.

Local package-integration evidence: [desktop](docs/evidence/native-0.1.3/desktop.png), [boot](docs/evidence/native-0.1.3/boot.png), [acceptance](docs/evidence/native-0.1.3/native-acceptance.json).

The VM test moves the pointer one pixel every minute to prevent ordinary inactivity blanking during a long observation. Session activation remains GDM's responsibility. The actual accelerator is recorded; KVM and TCG outcomes are reported separately.
