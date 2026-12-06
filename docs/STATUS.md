# Status — 2026-12-06

## NVIDIA MX250 edition

A separate NVIDIA580 ISO has passed real600-second KVM and TCG GNOME/Wayland boot gates. Actual closed 580.196.07 modules, matching 6.18.55 kernel and all four initrd modules are verified. Physical MX250 acceleration and hybrid offload are not tested. [Download and scope](nvidia-mx250.md). The standard image below remains available separately.

## Accepted boot release: 0.1.4

[Fresh ISO build and both acceptance gates](https://github.com/aalsabi/pearos/actions/runs/47661062183) succeeded. The actual image is `PearOS-GNOME-0.1.4-amd64-v3-26.12.06-4.iso`.

ISO SHA256: `b59009bda6bb418215f66bb49e3e9a46889f1498b66c8d04172f6e3268d1bdac`.

| Actual UEFI VM | Duration | Fresh probes | Result |
| --- | --- | --- | --- |
| KVM | 600 seconds | 188 | Animated pear/progress; same foreground Wayland Shell; all three extensions ACTIVE; final desktop; no guest crash |
| QEMU TCG | 600 seconds | 107 | Same checks passed; packaged SSE4.1 fallback observed in actual Shell environment |

The fallback was absent in the KVM Shell, as intended. Screenshots were manually inspected, not generated mockups. See [KVM proof](evidence/iso-0.1.4/kvm/) and [TCG proof](evidence/iso-0.1.4/tcg/). The image upload ran only after both complete VM tests and the actual TCG environment check succeeded.

[Download the accepted ISO artifact](https://github.com/aalsabi/pearos/actions/runs/47661062183/artifacts/15992713381). It is an Actions ZIP containing the ISO and build manifests; sign in to GitHub to download. Artifact retention currently ends 2027-03-06. The artifact ZIP digest is separate from the ISO digest: `6ddc460e459d1c28e335e90f7ae6912ef534e443c38888b3869c97002c741bfa`.

A [separate normal unmodified UEFI capture](https://github.com/aalsabi/pearos/actions/runs/47663557399) showed actual pear/progress motion at 26–29 seconds and the desktop from 41 seconds through 90 seconds, with no diagnostic kernel arguments and no keyboard events. [Normal boot proof](evidence/iso-0.1.4/normal-uefi/) records the identical input ISO SHA256. The accepted gates add only a temporary read-only serial probe to a scratch copy's EFI command line. Input ISO, kernel, initrd and root remain unchanged; no network or writable host share is exposed. No session is forced active. One-pixel pointer motion each minute prevents ordinary inactivity blanking during observation. All state/frame/crash requirements remain mandatory.

## Implemented repairs and validation

The original Booster init split a quoted Plymouth command string on spaces, truncating its fake kernel command line. The native patched init uses an actual argument vector and the systemd-compatible `/run/plymouth/pid` path. Two Go regressions verify these fixes. Late Plymouth exit previously rewound the display to another VT/greeter; pre-GDM `plymouth quit --retain-splash` repairs that handoff. GNOME's startup deadline is bounded at 180 seconds for slow first logins.

Three QEMU8.2 TCG hardware controls and an explicit 128-bit vector-width diagnostic faulted at AVX2 gather instructions in the software-rendering execution path. The SSE4.1 capability diagnostic passed, and the packaged solution now passed fresh-image TCG acceptance too. An executable systemd user-environment generator selects `GALLIUM_OVERRIDE_CPU_CAPS=sse4.1` only for `systemd-detect-virt --vm` = `qemu`, preserving explicit user settings. KVM, physical hosts and other hypervisors receive no override; native GPU driver selection is unchanged. This is a verified compatibility workaround, not a claimed upstream Mesa/LLVM/emulator root-cause patch. [Mesa capability documentation](https://docs.mesa3d.org/envvars.html#gallium-override-cpu-caps), [systemd virtualization identifiers](https://www.freedesktop.org/software/systemd/man/latest/systemd-detect-virt.html).

The first packaged 0.1.4 gate correctly withheld its ISO: KVM passed, TCG rendered the desktop with the same Shell and no crash, but a missing extension reading reset the final 30-second stability window. The old CLI path repeatedly spawned a separate 6–10-second extension-management helper. The observer now reads the actual states in one native, read-only `ListExtensions` RPC directly from Shell, with no service autostart. Missing/error states still fail, as do stale probes, restarted/background Shell, a static logo, final black display or any guest crash. Full crash-triggered kernel/Shell journals remain. Both 600-second gates, final 30-second stability and 20-second freshness were retained. [GNOME RPC implementation](https://raw.githubusercontent.com/GNOME/gnome-shell/51.0/js/ui/shellDBus.js), [ACTIVE state serialization](https://raw.githubusercontent.com/GNOME/gnome-shell/51.0/js/misc/extensionUtils.js).

[Native CI](https://github.com/aalsabi/pearos/actions/runs/47660991854) passed all 17 Python tests and the two Go build regressions, producing seven actual packages. All seven package bytes matched an independent earlier 0.1.4 build. Tests cover payloads, reversible init diversion/removal, root safety, deterministic permissions, signature tampering, isolated APT consumption and negative boot/state/frame cases. Detailed earlier failures and diagnostics remain in [progress.md](progress.md).

## Signed APT — published 0.1.4

[Signing and Pages deployment](https://github.com/aalsabi/pearos/actions/runs/47663487868) succeeded at https://aalsabi.github.io/pearos/. Independent HTTPS retrieval matched the committed trust anchor; GPG verified InRelease; isolated APT downloaded all seven 0.1.4 packages with SHA256 values identical to native CI. See [verification](remote-apt-verification.json). No packages were installed on the host.

The persistent signing key was stored with explicit user approval. Private backup remains outside the public repository and source artifacts. Release metadata expires after 30  days and requires a fresh signed publication; the public key expires 2027-12-06. PearOS retains upstream PikaOS repositories, keyrings, identifiers, kernel and live user. No host packages, APT sources or display settings were changed.

## Desktop and ARTCRAFT scope

GDM/GNOME/Wayland, original Tahoe-inspired panel/wallpaper, Orbit and bottom Dock are integrated. No KDE/SDDM desktop is supplied. Plymouth uses an original white pear, fade, actual progress interpolation and moving highlight, with password/question callbacks. Apple assets and a Liquid Glass compositor are not supplied.

WordCraft 0.20.1, GridCraft 0.20.0, DeckCraft 0.20.0 and PdfCraft 0.23.2 upstream source license files declare MIT OR Apache-2.0 and are retained. Four actual Linux Flatpak bundles matched locked SHA256 values; isolated OSTree inspection confirmed app IDs, Freedesktop 25.08 metadata and real ELF executables. They are provisioned in the image recipe, with competing office frontends excluded. Third-party/font notice audit, GUI stability and document round-trip acceptance remain open.

## Remaining acceptance and user actions

This is an experimental live-desktop foundation. Still unverified: real hardware/GPU and HiDPI coverage; actual/fallback Orbit application menus; representative documents opening/saving in all four ARTCRAFT apps; encrypted-disk prompts; installation to a disposable disk; first installed boot, update retention and Secure Boot.

The upstream PikaOS installer/welcome and technical identity remain visible. Full installer/About/GDM PearOS branding, comprehensive Nautilus/Settings redesign, custom store/welcome and a complete original icon set are not finished. No empty placeholder is represented as those applications. Use an isolated VM for evaluation until installer/hardware acceptance is completed. Save the ISO before the Actions artifact expires and republish signed APT metadata before its 30-day validity ends.
