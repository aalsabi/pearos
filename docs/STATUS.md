# Status — 2026-12-06

## Boot repair in 0.1.3

The shipped Booster init split a shell-quoted Plymouth command string on spaces, truncating its fake kernel command line. The literal broken format string was confirmed in the original executable. A failing Go regression now passes with a proper argument vector. A second regression fixes the initrd PID path to match systemd's `/run/plymouth/pid` condition.

The argument fix produced the actual animated logo during UEFI boot. Separately, late Plymouth termination switched the running user from tty2 back to tty1 and started another greeter. A pre-GDM `plymouth quit --retain-splash` handoff prevented that rewind. The fix does not force an inactive session active or replace GNOME.

Seven actual 0.1.3 packages were installed offline inside an isolated UEFI KVM guest. The native init's package-scoped dpkg diversion and PikaOS initramfs rebuild succeeded. Automatic foreground GNOME 51/Wayland, all three extensions ACTIVE, real animated boot frames and a desktop screenshot were observed. The same Shell PID remained healthy through guest uptime 455 seconds, with no kernel segfault. A 65.7-second observation accepted 20 real probes. An intentionally unfixed GDM root was correctly rejected after 180 seconds despite its working animated logo. [Local package-integration evidence](evidence/native-0.1.3/) is separate from fresh ISO acceptance.

## Native build and fresh ISO gate

The [0.1.3 native CI](https://github.com/aalsabi/pearos/actions/runs/47646014233) passed all 14 tests and built seven real packages: archive trust/source, native boot integration, branding/animation, GNOME defaults, Orbit extension/daemon, Dock and an explicit dependency metapackage. Two Go regressions run during the build. The native init from CI has the same SHA256 as the locally tested executable. Full compiled dependency licenses/notices, runtime notices and a hash manifest are included; MIT Booster source and patch are retained in the complete source archive.

The [first gated 0.1.3 ISO build](https://github.com/aalsabi/pearos/actions/runs/47646095536) was correctly rejected: animation passed, but extensions and the final desktop did not. The image upload was skipped. A local TCG reproduction showed the inherited 90-second Shell start deadline terminating a slow first login. A bounded 180-second deadline and an observer that waits for Shell readiness before querying extensions are now under clean VM retest; all 15 local tests pass. Fresh ISO acceptance remains pending. Image upload is conditional on an actual UEFI VM acceptance gate: animated logo/progress, active foreground Wayland user, one stable Shell PID, all three ACTIVE extensions, no guest crash and a final desktop frame. A stale probe, background Shell behind the greeter, final black display or static logo fails. Failure uploads contain only PNG/JSON/log evidence, never the unaccepted image. The observer adds a temporary serial probe only to a scratch copy's EFI command line; kernel, initrd and root are unchanged. No network or writable host share is exposed.

The [second TCG ISO gate](https://github.com/aalsabi/pearos/actions/runs/47648449399) also rejected the image: animated boot passed, but a guest crash was detected and the user session exited. No ISO was uploaded. Local QEMU11 TCG was extremely slow and did not pass its initial visual windows; later direct debugging found the Shell main thread in its GLib main loop rather than an identified extension loop. This does not establish the cause of the separate QEMU8.2 CI fault. An [actual KVM API probe](https://github.com/aalsabi/pearos/actions/runs/47650711746) confirmed API12 is usable on the hosted worker. The next ISO gate selects available hardware acceleration and records its actual accelerator; a KVM pass must never be described as a TCG fix. TCG crash compatibility remains open. In the local QEMU11 guest, later pointer activity revealed the real desktop and the PearOS panel/Orbit menu; the desktop extension reported ACTIVE. The guest default idle delay was 300 seconds, its session remained active and unlocked, and direct debugging found an idle GLib main loop. This later interactive diagnostic does not turn the failed initial windows into clean boot acceptance. The long-running observer now supplies one-pixel pointer activity every minute to prevent inactivity blanking while retaining every state/frame/crash requirement.

Historical 0.1.2 builds were not accepted: normal UEFI captures remained black/inactive, while a direct-kernel diagnostic reached a running session but later recorded a Shell segfault. That evidence did not establish the faulting library or justify blaming optional PAM/IBus/RTKit components. Old image artifacts must not be presented as the corrected release.

## Signed APT — published 0.1.2

[Signing and Pages deployment](https://github.com/aalsabi/pearos/actions/runs/47636091676) succeeded at https://aalsabi.github.io/pearos/. Independent HTTPS retrieval matched the committed public trust anchor; GPG verified InRelease; isolated APT downloaded all six 0.1.2 packages with exact expected SHA256 values. See [verification](remote-apt-verification.json). The 0.1.3 overlay is not published yet.

The dedicated signing secret was stored with explicit user approval; private backup remains outside the public repository and source artifacts. Release metadata expires after 30 days. The scoped PearOS overlay retains upstream PikaOS repositories, keys, identifiers, kernel and live user. No host packages, APT sources or display settings were changed.

## ARTCRAFT and desktop scope

WordCraft 0.20.1, GridCraft 0.20.0, DeckCraft 0.20.0 and PdfCraft 0.23.2 upstream source license files declare MIT OR Apache-2.0 and are retained. Four actual Linux Flatpak bundles matched locked SHA256 values; isolated OSTree inspection confirmed app IDs, Freedesktop 25.08 metadata and real ELF executables. They are provisioned by the image recipe, with competing office frontends excluded. Production third-party/font notice audit, GUI stability and document round-trip acceptance remain open.

The desktop uses GDM/GNOME/Wayland, an original Tahoe-inspired panel/wallpaper, Orbit and bottom Dock. No KDE/SDDM desktop is supplied. The Plymouth theme uses an original white pear, fade, interpolated actual boot progress and moving highlight; password/question callbacks preserve prompts. Apple assets and a Liquid Glass compositor are not supplied.

## Remaining acceptance

Still required: fresh complete ISO gate and normal unmodified UEFI observation; normal/HiDPI visual checks; actual and fallback Orbit application menus; four ARTCRAFT apps opening/saving representative documents; encrypted-disk prompt; installer disk selection and installation on a disposable virtual disk; first installed boot and update retention. Hardware, Secure Boot and GPU coverage are unverified.

A comprehensive Nautilus/Settings redesign, custom store/welcome and complete original icon set are not implemented. PikaOS installer backend and technical identifiers remain intact. Full installer/About/GDM PearOS identity requires further source integration and VM acceptance; replacing package names or binary strings is not represented as finished branding. This is an experimental distribution foundation, not a fully accepted installation release.
