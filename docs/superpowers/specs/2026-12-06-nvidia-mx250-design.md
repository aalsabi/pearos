# MX250 NVIDIA ISO

The user requires a real NVIDIA image and identified GeForce MX250, confirmed by read-only PCI inspection as10de:1d13. Existing0.1.4 is standard, not NVIDIA. Target a separately named NVIDIA580 ISO; retain its accepted GNOME/GDM/Wayland/Plymouth/TCG repairs and seven native packages. Do not modify the host or relabel the standard image.

Use PikaOS's closed580 driver with its matching6.18.55 legacy kernel and prebuilt modules. Its default open-driver enablement is incompatible with Pascal. The official580 support table lists MX250. Generic Nouveau alone does not meet this request. An installer-only driver download would not make the live image NVIDIA-ready.

Provide an explicit standard/nvidia-mx250 build variant. Pin the relevant Pika package versions; select the matching legacy kernel, copy NVIDIA EFI settings, and include all four NVIDIA modules in Booster. Before upload, verify actual installed driver versions, proprietary module license, matching kernel vermagic, initrd module contents, EGL/GLX userspace and correct boot arguments. Keep both600s VM gates and normal unmodified boot observation.

A virtual GPU test proves live GNOME/boot behavior, not physical MX250 acceleration. Do not detach/rebind the host GPU to manufacture a hardware test. Record that physical hybrid-graphics/offload acceptance requires a subsequent live-USB test on the user's machine.
