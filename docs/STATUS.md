# Status — 2026-12-06

## Package checks

Six actual `.deb` packages built locally. Payload extraction, Orbit/Dock schema compilation, bad ARTCRAFT checksum rejection and ISO local-host refusal pass. The six-test suite also verifies removal of inherited appearance hooks requiring uninstalled tools. `pearos-desktop` is explicitly a dependency metapackage. No dummy office/app-store/installer packages are presented as working apps.

## Signed APT checks

An ephemeral test key signed a real local repository. GPG verified it; isolated APT updated and downloaded `pearos-branding`; after modifying `InRelease`, APT rejected its signature. The test does not add sources or install packages on the host. The dedicated persistent key is configured in GitHub Actions and Pages publication succeeded. An independent HTTPS download matched the committed trust anchor; GPG verified the remote InRelease and isolated APT updated and downloaded pearos-branding successfully.

## ARTCRAFT checks

WordCraft 0.20.1, GridCraft 0.20.0, DeckCraft 0.20.0 and PdfCraft 0.23.2 upstream source license files were inspected and retained. Four actual x86_64 Linux Flatpak bundles downloaded successfully and matched pinned release SHA256 hashes. All four bundles imported into a separate OSTree inspection repository and contain correct IDs, Freedesktop 25.08 metadata and actual ELF application binaries. They have not been installed or launched on the current host. Full runtime and document interoperability checks remain pending.

## ISO checks

Locked PikaOS GNOME builder preparation succeeds locally without privileged work. PearOS uses GDM/Wayland; upstream SDDM autologin configuration is replaced. The real ISO workflow will attempt to pull the official PikaOS base, install native packages and pinned ARTCRAFT Flatpaks, run policy checks and produce a UEFI ISO plus manifests. No bootable image or installer success is claimed before that workflow succeeds and VM tests pass. The direct registry manifest probe returned HTTP 403 from this environment.

## Desktop and installer acceptance

Pending: first GNOME Wayland login; all three extensions loaded; dock/panel visuals at normal/HiDPI scale; real and fallback Orbit menus; four ARTCRAFT applications opening/saving representative documents; installer disk selection and installation in a disposable VM; first installed boot; updates retaining PikaOS repos/keys/kernel; disk-unlock prompt; About/GDM/installer branding. Comprehensive application redesign, custom store/welcome, original complete icon set and hardware/Secure Boot validation are not implemented.

## Remote checks

Published foundation commit: `6391bb2f4cf26e3152a4ccbf70182bee0a206a40`. [Native package and APT CI run](https://github.com/aalsabi/pearos/actions/runs/47634797992) succeeded, including artifact upload and ISO configuration preparation. [ISO build run](https://github.com/aalsabi/pearos/actions/runs/47634798040) is in progress; package build and four ARTCRAFT downloads passed. [Signed APT publication](https://github.com/aalsabi/pearos/actions/runs/47635031776) succeeded at https://aalsabi.github.io/pearos/ and remote APT consumption was verified. VM boot/install validation remains pending.

Version 0.1.1 normalizes package payload permissions across builder umasks; a regression test compares byte-for-byte .deb hashes from two independent builds.

The native desktop now depends on pearos-archive-keyring, which ships the committed public trust anchor and a Signed-By-scoped PearOS APT source. PikaOS sources and keys remain untouched.

Boot animation request: version 0.1.2 replaces the initial static text splash with an original white PearOS logo, fade-in, smoothly interpolated boot progress and animated bar highlight on a near-black background. Password/question callbacks show input prompts without revealing passwords. The UEFI evidence workflow captures frames at 15, 45, 120 and 300 seconds; runtime animation acceptance requires those VM frames.
