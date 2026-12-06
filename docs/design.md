# PearOS foundation design — 2026-12-06

User-approved direction: an independently packaged PikaOS derivative, GNOME/Wayland, Tahoe-inspired original artwork, Orbit global menu, ARTCRAFT office, no KDE, native desktop via APT and third-party applications via Flatpak. Existing NexOS/OryxOS repositories are references, not publication targets. Work only in this new checkout; never install packages on the current host.

Approaches already discussed: customizing a PikaOS image is easy but hard to update; a complete fork is unnecessarily expensive; an additive APT overlay is the agreed approach. Keep PikaOS package names, keys, repository configuration, kernel, and machine identifiers. Own only PearOS assets/settings/extensions. Avoid replacing base-files or changing ID=pika; show PearOS in desktop branding without breaking base tools. Full installer/About identity needs a separately tested integration.

Build six packages: pearos-branding (original SVG wallpaper/logo and Plymouth script), pearos-settings (compiled GNOME defaults and dconf profile), pearos-orbit (pinned extension and Python daemon), pearos-desktop (explicit dependency metapackage, honestly identified as such). Build pearos-dock from a pinned complete Dash to Dock source snapshot. Add pearos-archive-keyring with the actual public trust anchor and scoped deb822 APT source so image installations receive overlay updates. No fake app store, installer or office packages.

ARTCRAFT: verify WordCraft, GridCraft, DeckCraft and PdfCraft source licenses and native Linux Flatpak bundles; pin release URLs and SHA256. Include them offline in the image and install as system Flatpaks with required runtimes. Retain license files and upstream attribution; do not claim a complete Microsoft Office replacement or working global-menu export.

APT: generate Packages/Release, sign with a supplied GPG key, publish public key and fingerprint. CI uses an ephemeral key ONLY for integration tests. Production signing requires a persistent user-controlled secret. Pages deployment is opt-in and only after signing passes.

ISO: adapt a pinned PikaOS GNOME builder, retain its technical base and installer, apply PearOS late in the image build, remove competing office apps and gaming frontends, reject installed KDE packages. Run only on disposable privileged GitHub Actions workers. No local root execution. A successful build is not a boot/install test; track these separately.

Acceptance: inspect built .debs and extract payloads without installing; compile schemas; execute repository signature and isolated APT download tests; validate workflow/configuration; publish only to a verified authorized PearOS repository; report CI, boot, installer and visual checks truthfully.
