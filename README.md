# PearOS

Experimental **PikaOS-based GNOME / Wayland** desktop foundation. GDM is the display manager. There is no KDE or SDDM desktop configuration in the PearOS overlay.

**This is not a finished or boot-tested distribution release.** Real `.deb` packages build today; ISO boot, installer branding, and desktop visual acceptance are tracked separately in [STATUS.md](docs/STATUS.md).

## Native packages

| Package | Real contents |
| --- | --- |
| `pearos-archive-keyring` | Dedicated public archive key and Signed-By-scoped APT source |
| `pearos-branding` | Original SVG wallpaper/logo, background catalogue, animated macOS-inspired Plymouth logo/progress theme |
| `pearos-settings` | GNOME defaults, dconf profile, original Shell panel styling/brand menu |
| `pearos-orbit` | Pinned Orbit extension, compiled schema and Python companion daemon |
| `pearos-dock` | Pinned Dash to Dock, compiled styles/schemas and translations |
| `pearos-desktop` | Explicit dependency **metapackage**, not a desktop application |

GNOME Shell 48–51 is required by the integrated extensions. Native desktop/system integration uses APT; third-party applications use Flatpak. The ISO provisioning recipe includes **WordCraft, GridCraft, DeckCraft and PdfCraft** with locked upstream Linux Flatpak bundles. No fake `pearos-artcraft` package or competing office suite is supplied. Upstream licenses and precise pins are recorded in [upstream.lock.json](upstream.lock.json) and [licenses/](licenses/).

The appearance is an original Tahoe-inspired starting point: bottom dock, left window controls, translucent dark panel and alpine lake artwork. It does not reproduce Apple's assets or Liquid Glass compositor. GTK/libadwaita applications, GNOME Settings and Nautilus are not comprehensively redesigned.

## Build without installing on your computer

Use a disposable Linux build environment with Python 3.12+, `dpkg-deb`, `apt-ftparchive`, GnuPG, GLib tools, gettext and sassc already available:

```sh
python3 scripts/build.py
sh scripts/source.sh
python3 -m unittest discover -s tests -v
```

This produces six packages under `dist/debs/` and complete PearOS/Orbit/Dock source under `dist/pearos-source.tar.gz`. Tests extract packages, check root safety and corrupt-download rejection, then sign an isolated APT repository, download a real package through APT and reject signature tampering. They never install packages on the current host. CI publishes these outputs as the `pearos-native-foundation` Actions artifact.

```sh
python3 scripts/fetch-artcraft.py  # download and SHA256-check; no installation
python3 scripts/iso.py --out build/prepared-iso  # prepare only
```

The privileged image build refuses local execution. The [Experimental GNOME ISO](.github/workflows/iso.yml) workflow runs on a disposable privileged Actions container. It retains PikaOS repositories, keys, kernel, `pikaos` live user and installer integration. It records actual package/Flatpak/base-container manifests. It fails rather than publishing an incomplete image if upstream availability, dependency resolution, Flatpak installation or desktop-policy checks fail. Secure Boot is not claimed.

## APT publication

[Publish signed APT repository](.github/workflows/apt-pages.yml) is configured with a dedicated persistent signing key and GitHub Pages. See [publication instructions](docs/PUBLISHING.md). Ephemeral CI test keys are **not** production trust roots. The signed overlay at https://aalsabi.github.io/pearos/ has passed independent GPG and isolated APT update/download verification.

PikaOS technical identifiers and upstream attribution are preserved. Broader installer/About branding remains an integration task. See [upstream evidence](docs/upstreams.md) and [design](docs/design.md).
