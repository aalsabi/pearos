# Status — 2026-12-06

## Native package checks

Six real 0.1.2 `.deb` packages build: archive keyring/source, branding/animated boot, GNOME settings, Orbit extension/daemon, Dock, and explicit desktop dependency metapackage. [GitHub CI](https://github.com/aalsabi/pearos/actions/runs/47638615008) passed. The full eight-test suite checks extracted payloads and PNG boot assets, source hash/tamper rejection, local ISO-build refusal, inherited-hook removal, byte-identical builds across two umasks, and isolated signed APT consumption/tamper rejection. GNOME schemas also compiled and returned the intended wallpaper, extensions, left controls and bottom dock settings in an isolated memory backend.

## Signed APT checks

[0.1.2 signing and Pages deployment](https://github.com/aalsabi/pearos/actions/runs/47636091676) succeeded at https://aalsabi.github.io/pearos/. Independent HTTPS retrieval matched the committed public trust anchor; GPG verified InRelease; isolated APT updated and downloaded all six packages. Their SHA256 hashes exactly matched independent local builds. See remote-apt-verification.json. No APT source or package was installed on the current host.

The dedicated signing secret was added with explicit user approval. The private key/revocation backup is stored separately from the public repository and source artifacts. Release metadata expires after 30 days; republish before expiry. pearos-archive-keyring enables only the scoped PearOS overlay source; upstream PikaOS repositories/keys/IDs/kernel remain intact.

## ARTCRAFT checks

WordCraft 0.20.1, GridCraft 0.20.0, DeckCraft 0.20.0 and PdfCraft 0.23.2 upstream source license files declare MIT OR Apache-2.0 and are retained. Four actual x86_64 Linux Flatpak bundles downloaded and matched locked SHA256 values. Import into an isolated OSTree inspection repository confirmed correct app IDs, Freedesktop 25.08 metadata and real ELF executables. No ARTCRAFT application was installed or launched on the host. Production third-party notice/font audit, GUI stability and document round-trip acceptance remain open. Competing office frontends are excluded by the image policy.

## ISO checks

The [0.1.2 image build](https://github.com/aalsabi/pearos/actions/runs/47636642330) completed native package and all four Flatpak provisioning, policy checks, UEFI layout inspection and upload. [Download artifact 15982538356](https://github.com/aalsabi/pearos/actions/runs/47636642330/artifacts/15982538356) is 3,874,074,533 bytes (ZIP SHA256 a6a532d39ad5c66d3864599b84f98ab1dd7931c5b25bd879be824c5ed9a1ca83); its image is PearOS-GNOME-0.1.2-amd64-v3-26.12.06-4.iso. This is an experimental build, not an accepted installation image. Full builds run only on disposable privileged Actions workers.

PikaOS OCI access works on the Actions worker despite a direct manifest probe returning 403 from the development environment. Actual container/package/Flatpak manifests and ISO SHA256 are recorded. GDM/Wayland is used, the inherited SDDM configuration hook is replaced, and final policy checks reject SDDM/Plasma/KWin and competing office apps.

## Boot animation and VM checks

The 0.1.2 theme uses an original white PearOS logo, fade-in, smoothly interpolated actual boot progress and animated highlight on a near-black background. Password/question callbacks preserve input prompts. The UEFI evidence workflow captures frames at 15, 45, 120 and 300 seconds. QEMU's split OVMF firmware is supplied using read-only CODE pflash and a private copied VARS file; a bounded local firmware-only launch verified this configuration without host changes. Both the initial and animated image five-minute UEFI captures showed rEFInd followed by black frames. A successful capture job does not constitute desktop acceptance. The [600-second normal UEFI observation](https://github.com/aalsabi/pearos/actions/runs/47638687356) also failed visual acceptance: its final frame says “Display output is not active.” (artifact 15983785619). The normal EFI path and the Plymouth animation remain visually unverified.

The [direct-kernel diagnostic](https://github.com/aalsabi/pearos/actions/runs/47637829165) mounted the live filesystem, initialized virtio DRM and started GDM. The [guest journal diagnostic](https://github.com/aalsabi/pearos/actions/runs/47638642166) then confirmed GDM autologin for pikaos, a Wayland session, GNOME Shell/mutter 51.0 and the session entering its running state. However, the final screen was black and a subsequent GNOME Shell process segfault was recorded around guest uptime 218 seconds. This does not establish the crash's library or cause, or prove the normal EFI path reaches the same state. Missing optional PAM keyring/ibus/RTKit components also appear in the log and need triage; they are not established as the crash cause. Preserve the logs before changing graphics or session configuration.


## Remaining integration and acceptance

Pending: actual Wayland login; all three extensions loaded; dock/panel visuals at normal/HiDPI scale; actual and fallback Orbit menus; four ARTCRAFT apps opening/saving representative documents; disk-unlock prompt; installer disk selection/installation in a disposable VM; first installed boot and update retention. Comprehensive Nautilus/Settings redesign, custom store/welcome, a complete original icon set and hardware/Secure Boot validation are not implemented.

PikaOS technical identifiers and installer backend remain intact. The installer embeds visible names in Rust translations and constants; its full PearOS branding requires a source rebuild and VM acceptance, rather than replacing package names or rewriting binary strings. Required installer development libraries are absent locally and were not installed on the host. About/GDM/installer identity should not be represented as fully finished.


## Next required work

1. Obtain a GNOME Shell crash backtrace/library mapping in the disposable guest and compare the same image with an alternate virtual graphics configuration and a KVM-capable test. Do not assume the missing optional components caused the crash.
2. Collect serial logs through the actual EFI loader path, preserving the image under test, to distinguish normal-loader behavior from the diagnostic direct-kernel path.
3. After a real desktop appears, verify Plymouth frames/prompts, extension state and ARTCRAFT document workflows; then test installation and first installed boot on an expendable virtual disk. These checks must pass before calling this a release.

No additional user permission or host installation is needed for those disposable CI diagnostics. The current delivered milestone is a working packaging/archive foundation with a built but unaccepted experimental ISO.
