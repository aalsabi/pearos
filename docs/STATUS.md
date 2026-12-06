# Status — 2026-12-06

## Boot repair in 0.1.3

The shipped Booster init split a shell-quoted Plymouth command string on spaces, truncating its fake kernel command line. The literal broken format string was confirmed in the original executable. A failing Go regression now passes with a proper argument vector. A second regression fixes the initrd PID path to match systemd's `/run/plymouth/pid` condition.

The argument fix produced the actual animated logo during UEFI boot. Separately, late Plymouth termination switched the running user from tty2 back to tty1 and started another greeter. A pre-GDM `plymouth quit --retain-splash` handoff prevented that rewind. The fix does not force an inactive session active or replace GNOME.

Seven actual 0.1.3 packages were installed offline inside an isolated UEFI KVM guest. The native init's package-scoped dpkg diversion and PikaOS initramfs rebuild succeeded. Automatic foreground GNOME 51/Wayland, all three extensions ACTIVE, real animated boot frames and a desktop screenshot were observed. The same Shell PID remained healthy through guest uptime 455 seconds, with no kernel segfault. A 65.7-second observation accepted 20 real probes. An intentionally unfixed GDM root was correctly rejected after 180 seconds despite its working animated logo. [Local package-integration evidence](evidence/native-0.1.3/) is separate from fresh ISO acceptance.

## Native build and fresh ISO gate

The [native CI](https://github.com/aalsabi/pearos/actions/runs/47652898473) passed all 16 tests and built seven real packages. Two Go regressions run during the build. The native init from CI has the same SHA256 as the locally tested executable. Compiled dependency licenses/notices, runtime notices and a hash manifest are included; MIT Booster source and patch remain in the complete source archive.

The [fresh ISO build and acceptance](https://github.com/aalsabi/pearos/actions/runs/47651891345) **passed**. The actual UEFI/KVM VM ran for 600 seconds: 181 probes, one stable foreground GNOME 51 Wayland Shell, all three extensions ACTIVE, animated pear/progress and a final desktop frame, with no guest crash. The ISO artifact was uploaded only after this gate succeeded. Image: `PearOS-GNOME-0.1.3-amd64-v3-26.12.06-4.iso`; SHA256 `bdf101746ac1af054a63881df4bfa64b3d39ed9f955284de0768b87d9c6edf73`. See [actual boot](evidence/iso-0.1.3/boot.png), [desktop](evidence/iso-0.1.3/desktop-final.png), [acceptance](evidence/iso-0.1.3/acceptance.json) and [guest probes](evidence/iso-0.1.3/guest-probes.json).

An independent [normal, unmodified UEFI boot](https://github.com/aalsabi/pearos/actions/runs/47654298677) of that same SHA256 also showed the desktop from 45 seconds through 300 seconds. This capture added no diagnostic kernel arguments. A [second normal capture](https://github.com/aalsabi/pearos/actions/runs/47655389025), with no keyboard events or diagnostic kernel arguments, showed the original pear/progress at 26–29 seconds and the desktop from 41 seconds through 90 seconds. [Normal boot evidence](evidence/normal-0.1.3/) records the unchanged image SHA256.

The gate adds a temporary read-only serial probe only to a scratch copy's EFI command line; the input image, kernel, initrd and root remain unchanged. It exposes no network or writable host share and never forces session activation. One-pixel pointer activity each minute prevents ordinary inactivity blanking. Failure uploads contain only PNG/JSON/log evidence, never the rejected image.

Earlier TCG gates were correctly rejected: [first](https://github.com/aalsabi/pearos/actions/runs/47646095536) animated but no accepted desktop; [second](https://github.com/aalsabi/pearos/actions/runs/47648449399) detected a guest crash. A local TCG reproduction identified an inherited 90-second Shell startup deadline; the package now supplies a bounded 180-second deadline. Local QEMU11 later displayed the real desktop after pointer wakeup, but missed strict initial windows, so that interactive diagnostic is not a clean fresh ISO pass. The [three-profile comparison](https://github.com/aalsabi/pearos/actions/runs/47654375018) rejected max/virtio, Haswell-v3/virtio and Haswell-v3/VGA on QEMU8.2.2: all animated, then segfaulted at an AVX2 gather instruction; one faulting thread is explicitly llvmpipe-1. This narrows the fault to the software rendering execution path but does not establish whether Mesa/LLVM or emulation is responsible. The [vector-width128 diagnostic](https://github.com/aalsabi/pearos/actions/runs/47655719840) still faulted with its setting confirmed in the Shell environment. The [SSE4.1 capability diagnostic](https://github.com/aalsabi/pearos/actions/runs/47655993488) **passed all checks for600s**: 64fresh probes, same foreground Shell, all3ACTIVE extensions, animated boot, final desktop and no guest crash. The actual Shell environment confirmed the override. [Diagnostic scope/evidence](evidence/tcg-sse-diagnostic/) clearly records the scratch-copy kernel setting; it is not unmodified-image acceptance.

## 0.1.4 TCG compatibility candidate

A real executable systemd user-environment generator now selects Mesa's `GALLIUM_OVERRIDE_CPU_CAPS=sse4.1` only when `systemd-detect-virt --vm` reports `qemu` (software virtualization without KVM). KVM, physical hosts and other hypervisors receive no override, and explicit user settings win. Native GPU driver selection is unchanged. This avoids the demonstrated llvmpipe AVX2 gather fault path; it does not claim an upstream emulator/Mesa root-cause patch. [Mesa documents the capability override](https://docs.mesa3d.org/envvars.html#gallium-override-cpu-caps); [systemd documents qemu versus kvm detection](https://www.freedesktop.org/software/systemd/man/latest/systemd-detect-virt.html).

The0.1.4 image must pass both the normal automatic-accelerator gate and a separate600s TCG gate before upload, with the actual packaged override observed inside the Shell. Fresh0.1.4 image acceptance and publication are pending. Published signed APT and accepted KVM image remain0.1.3 until those checks complete.

Historical 0.1.2 builds were not accepted: normal UEFI captures remained black/inactive, while a direct-kernel diagnostic reached a running session but later recorded a Shell segfault. That evidence did not establish the faulting library or justify blaming optional PAM/IBus/RTKit components. Old image artifacts must not be presented as the corrected release.

## Signed APT — published 0.1.3

[Signing and Pages deployment](https://github.com/aalsabi/pearos/actions/runs/47656503654) succeeded at https://aalsabi.github.io/pearos/. Independent HTTPS retrieval matched the committed public trust anchor; GPG verified InRelease; isolated APT downloaded all seven 0.1.3 packages with SHA256 values identical to the independent native CI artifact. See [verification](remote-apt-verification.json). No packages were installed on the host.

The dedicated signing secret was stored with explicit user approval; private backup remains outside the public repository and source artifacts. Release metadata expires after 30 days. The scoped PearOS overlay retains upstream PikaOS repositories, keys, identifiers, kernel and live user. No host packages, APT sources or display settings were changed.

## ARTCRAFT and desktop scope

WordCraft 0.20.1, GridCraft 0.20.0, DeckCraft 0.20.0 and PdfCraft 0.23.2 upstream source license files declare MIT OR Apache-2.0 and are retained. Four actual Linux Flatpak bundles matched locked SHA256 values; isolated OSTree inspection confirmed app IDs, Freedesktop 25.08 metadata and real ELF executables. They are provisioned by the image recipe, with competing office frontends excluded. Production third-party/font notice audit, GUI stability and document round-trip acceptance remain open.

The desktop uses GDM/GNOME/Wayland, an original Tahoe-inspired panel/wallpaper, Orbit and bottom Dock. No KDE/SDDM desktop is supplied. The Plymouth theme uses an original white pear, fade, interpolated actual boot progress and moving highlight; password/question callbacks preserve prompts. Apple assets and a Liquid Glass compositor are not supplied.

## Remaining acceptance

Still required: broader normal/HiDPI visual checks; actual and fallback Orbit application menus; four ARTCRAFT apps opening/saving representative documents; encrypted-disk prompt; installer disk selection and installation on a disposable virtual disk; first installed boot and update retention. Hardware, Secure Boot and GPU coverage are unverified.

A comprehensive Nautilus/Settings redesign, custom store/welcome and complete original icon set are not implemented. PikaOS installer backend and technical identifiers remain intact. Full installer/About/GDM PearOS identity requires further source integration and VM acceptance; replacing package names or binary strings is not represented as finished branding. This is an experimental distribution foundation, not a fully accepted installation release.
