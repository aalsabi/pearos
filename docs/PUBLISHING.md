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
