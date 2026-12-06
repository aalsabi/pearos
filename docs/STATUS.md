# Status — 2026-12-06

## Native package checks

Six real 0.1.2 `.deb` packages build: archive keyring/source, branding/animated boot, GNOME settings, Orbit extension/daemon, Dock, and explicit desktop dependency metapackage. [GitHub CI](https://github.com/aalsabi/pearos/actions/runs/47635984717) passed. The full six-test suite checks extracted payloads and PNG boot assets, source hash/tamper rejection, local ISO-build refusal, inherited-hook removal, byte-identical builds across two umasks, and isolated signed APT consumption/tamper rejection. GNOME schemas also compiled and returned the intended wallpaper, extensions, left controls and bottom dock settings in an isolated memory backend.

## Signed APT checks

[0.1.2 signing and Pages deployment](https://github.com/aalsabi/pearos/actions/runs/47636091676) succeeded at https://aalsabi.github.io/pearos/. Independent HTTPS retrieval matched the committed public trust anchor; GPG verified InRelease; isolated APT updated and downloaded all six packages. Their SHA256 hashes exactly matched independent local builds. See remote-apt-verification.json. No APT source or package was installed on the current host.

The dedicated signing secret was added with explicit user approval. The private key/revocation backup is stored separately from the public repository and source artifacts. Release metadata expires after 30 days; republish before expiry. pearos-archive-keyring enables only the scoped PearOS overlay source; upstream PikaOS repositories/keys/IDs/kernel remain intact.

## ARTCRAFT checks

WordCraft 0.20.1, GridCraft 0.20.0, DeckCraft 0.20.0 and PdfCraft 0.23.2 upstream source license files declare MIT OR Apache-2.0 and are retained. Four actual x86_64 Linux Flatpak bundles downloaded and matched locked SHA256 values. Import into an isolated OSTree inspection repository confirmed correct app IDs, Freedesktop 25.08 metadata and real ELF executables. No ARTCRAFT application was installed or launched on the host. Production third-party notice/font audit, GUI stability and document round-trip acceptance remain open. Competing office frontends are excluded by the image policy.

## ISO checks

The [first image build](https://github.com/aalsabi/pearos/actions/runs/47634907228) completed package/Flatpak provisioning and policy checks and produced a complete ISO artifact. Its UEFI capture reached rEFInd, then showed a black display at 45, 120 and 300 seconds. This is a boot acceptance failure/unknown, not a passed desktop test. Serial direct-kernel diagnostics have been added to distinguish loader, kernel/root and graphics failures. It uses the earlier 0.1.0 payload, so it is retained for initial boot diagnostics, not as the final animated image. A subsequent build will include 0.1.2, the animated boot theme and PearOS APT activation. Preparation is pinned to the upstream GNOME builder; full builds run only on disposable privileged Actions workers.

PikaOS OCI access works on the Actions worker despite a direct manifest probe returning 403 from the development environment. Actual container/package/Flatpak manifests and ISO SHA256 are recorded. GDM/Wayland is used, the inherited SDDM configuration hook is replaced, and final policy checks reject SDDM/Plasma/KWin and competing office apps.

## Boot animation and VM checks

The 0.1.2 theme uses an original white PearOS logo, fade-in, smoothly interpolated actual boot progress and animated highlight on a near-black background. Password/question callbacks preserve input prompts. The UEFI evidence workflow captures frames at 15, 45, 120 and 300 seconds. QEMU's split OVMF firmware is supplied using read-only CODE pflash and a private copied VARS file; a bounded local firmware-only launch verified this configuration without host changes. The first image screenshots have been inspected: firmware menu appears, followed by a black display. The new animated image remains unaccepted until its screenshots and serial diagnostics are reviewed; a successful capture job alone does not constitute desktop acceptance.

## Remaining integration and acceptance

Pending: actual Wayland login; all three extensions loaded; dock/panel visuals at normal/HiDPI scale; actual and fallback Orbit menus; four ARTCRAFT apps opening/saving representative documents; disk-unlock prompt; installer disk selection/installation in a disposable VM; first installed boot and update retention. Comprehensive Nautilus/Settings redesign, custom store/welcome, a complete original icon set and hardware/Secure Boot validation are not implemented.

PikaOS technical identifiers and installer backend remain intact. The installer embeds visible names in Rust translations and constants; its full PearOS branding requires a source rebuild and VM acceptance, rather than replacing package names or rewriting binary strings. Required installer development libraries are absent locally and were not installed on the host. About/GDM/installer identity should not be represented as fully finished.

Latest runtime evidence: 0.1.2 ISO run 47636642330 built and uploaded successfully (artifact 15982538356, 3,874,074,533 bytes). Five-minute UEFI capture 47637823159 also showed a menu followed by black frames; the animation has not yet been visually verified. Direct-kernel diagnostic 47637829165 reached the live root, initialized virtio DRM, started GDM, and completed systemd userspace startup. This rules out a missing live filesystem in that diagnostic path, but does not prove the normal EFI path or GUI. Guest GDM/session journals and a longer EFI observation are the next acceptance checks. The local suite now has eight passing tests.
