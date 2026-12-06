# NVIDIA 580 edition for GeForce MX250

Status: the real NVIDIA ISO passed both 600-second KVM and TCG boot gates. Native CI passed 20 tests; all seven native packages match accepted 0.1.4 exactly. Physical GPU testing remains outstanding. The standard 0.1.4 ISO is a separate edition.

[Download NVIDIA ISO](https://github.com/aalsabi/pearos/actions/runs/47694929128/artifacts/16007584559) · [successful build](https://github.com/aalsabi/pearos/actions/runs/47694929128) · [actual payload report](evidence/nvidia-mx250-0.1.4/nvidia-payload.json). GitHub sign-in may be required; the artifact expires 2027-03-06.

ISO SHA256: `17c2ac8a135375ffa3a9bcc3c2a9bad4adcfc2f141a1c1cf2d21611968d07cd6`.

Prepare this variant without installation with `python3 scripts/iso.py --variant nvidia-mx250 --out build/prepared-nvidia`. The ISO workflow defaults to this variant and also exposes the standard edition.

The GP108M/Pascal MX250 requires NVIDIA's proprietary kernel module. PikaOS's default open-driver hook is not suitable for this card. This profile selects actual driver 580.196.07 and kernel 6.18.55-pikaos with matching prebuilt modules; exact archive package versions are in `iso/nvidia-mx250.json`. The transitional `pika-nvidia-driver` package's 620 version number is not the installed driver version.

The builder checks installed package versions, the actual core module's NVIDIA license and580 version, every module's kernel vermagic, all four modules inside the actual Booster initrd, NVIDIA EGL/GLX libraries and the real nvidia-smi executable. Failure prevents ISO publication. The separate image name contains `NVIDIA-580`.

Sources: [NVIDIA's kernel module compatibility explanation](https://developer.nvidia.com/blog/nvidia-transitions-fully-towards-open-source-gpu-kernel-modules/) and [580 supported GPUs, including MX250 1D13 and 1D52](https://download.nvidia.com/XFree86/Linux-x86_64/580.95.05/README/supportedchips.html).

## Verification scope

The VM checks exercise actual GNOME/GDM/Wayland, all three Shell extensions and the original animated PearOS Plymouth theme for 600 seconds with accelerated and emulated virtual CPUs. They do not contain an MX250 and cannot prove physical GPU acceleration, hybrid graphics offload, suspend/resume, external display routing or Secure Boot compatibility.

The existing0.1.4 native packages and signed APT repository are retained. Independent CI rebuilding confirms all seven package files are byte-identical to the accepted standard 0.1.4 packages.

## Physical live-USB check still required

Boot the NVIDIA ISO as a live session before installing. Check the animation, login, desktop, Settings, window movement, suspend/resume and any external display. Inside that live session, `nvidia-smi` should identify the MX250 and driver 580.196.07; `uname -r` should show6.18.55-pikaos. `modinfo -F license nvidia` should report NVIDIA. An Intel renderer for the ordinary desktop can be correct on a hybrid laptop: a separate offload check is needed to establish that applications can use the MX250. These physical checks have not been performed by this project in CI.

No driver is installed on the development host and no GPU is detached from it.

## Normal unchanged-image boot

Run47697893107 completed a300-second KVM observation of the same ISO SHA256 with `diagnostic_kernel=false`. The actual PearOS logo/progress moves at28–31 seconds (bar spans6,7,12,16); the desktop appears at41 seconds and is visible at300 seconds. No keyboard input occurs before120 seconds; Escape at120 and Alt-F4 at180 are recorded interactions, not forced login or session activation. [Normal boot record](evidence/nvidia-mx250-0.1.4/normal-uefi/visual-inspection.json) · [first desktop](evidence/nvidia-mx250-0.1.4/normal-uefi/desktop-first.png).

[Payload checks](evidence/nvidia-mx250-0.1.4/nvidia-payload.json) · [KVM acceptance](evidence/nvidia-mx250-0.1.4/kvm/acceptance.json) · [TCG acceptance](evidence/nvidia-mx250-0.1.4/tcg/acceptance.json).
