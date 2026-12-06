# Publish signed APT packages

Repository: https://github.com/aalsabi/pearos

Current setup: dedicated public trust anchor is committed under keys/, APT_SIGNING_KEY is stored as an Actions secret with user approval, and Pages source is GitHub Actions. The first signed deployment and independent remote APT verification succeeded on 2026-12-06. The steps below explain recreation/rotation.

1. Create a persistent offline-backed-up GPG signing key. Keep its secret key out of Git, source archives and artifacts. A dedicated signing-only key is preferable.
2. Export the public key to `keys/pearos-archive-keyring.gpg`; commit its full fingerprint (one line) as `keys/FINGERPRINT.txt`. Export the ASCII-armored secret key and place it in the repository Actions secret **APT_SIGNING_KEY**. The current workflow expects a key usable noninteractively without a passphrase; if using an encrypted key, adapt signing to loopback passphrase from a second secret.
3. Set Settings → Pages → Build and deployment → Source to **GitHub Actions**.
4. Run **Publish signed APT repository** on the trusted default branch. The workflow builds/tests first, imports the secret into temporary storage, signs, checks the public key matches the committed trust anchor, deploys Pages, and removes the temporary secret. Do not use a CI test key for publication.
5. Verify the deployment URL and the full fingerprint through an independent channel. Only then install the public key and add a `Signed-By`-scoped source on a **test VM**. Do not use `trusted=yes`, `apt-key`, or disable signature checks.

Verified deployed URL: `https://aalsabi.github.io/pearos/`.

```text
Types: deb
URIs: https://aalsabi.github.io/pearos/
Suites: pearos
Components: main
Architectures: amd64
Signed-By: /etc/apt/keyrings/pearos-archive-keyring.gpg
```

The overlay supplements PikaOS sources; keep `pika-sources`, its keyring, upstream `ID`/`ID_LIKE` and `kernel-pika`. Do not replace the distribution's sources with Debian or the PearOS overlay.

Release metadata expires after 30 days; republish before expiry. Keep older published package versions during upgrades if stable repository retention is needed; the current foundation publishes the selected build only. Pages hosting and package size limits should be revisited before adding large native applications. ARTCRAFT is deliberately delivered by Flatpak, outside this APT overlay.

## Version 0.1.3 boot gate

ISO builds are manually dispatched on the chosen source revision. The image upload step runs only after `scripts/boot_acceptance.py` passes an actual disposable UEFI VM test. PNG/JSON/log evidence is uploaded on failure; the unaccepted image is not. The test verifies foreground Wayland login, stable Shell, three ACTIVE extensions, no guest crash, actual animated logo/progress and a final desktop frame. It does not activate a hidden user session to obtain a passing result.

Native build workers use Go1.26.11 and patch in addition to the earlier tools. The `pearos-boot` package preserves PikaOS's Booster updater and original init via a package-scoped diversion, pins compatible Booster0.12.x, and regenerates initramfs on install/removal. Its static dependencies' full licenses/notices and a hash manifest are included under `/usr/share/doc/pearos-boot/third-party`. Removing the boot package restores the upstream init; it also removes PearOS's boot fix.

Slow first login retains upstream Shell readiness/failure handling with a bounded 180-second startup deadline. The observer waits for the Shell unit to report active before querying extensions, records periodic user journals and immediate kernel/Shell fault evidence, and observes the actual VM for 600 seconds. It prefers available KVM and falls back to TCG, recording the selected accelerator. Report TCG failures separately; a KVM pass does not establish a TCG fix. A longer observation does not bypass visual/state/crash checks.

The observer supplies one pixel of relative pointer motion each minute during the long observation. This prevents ordinary inactivity blanking; it does not click, log in or switch sessions. Frame, foreground, extension, stability and crash requirements remain mandatory.
