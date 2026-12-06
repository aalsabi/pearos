# Implementation plan

1. Record upstream commit/release/license evidence in upstream.lock.json and docs/upstreams.md; download only pinned inputs and verify SHA256 before use.
2. Write failing integration tests for package payload extraction, root safety, tamper rejection, and signed APT consumption. Implement scripts/build.py and scripts/repository.py to pass them without host installation.
3. Author original branding assets and GNOME settings; package Orbit source/daemon and license. Keep PearOS dependency metadata explicit.
4. Add CI that builds packages, runs tests, stores .deb/source artifacts; add separately gated production Pages signing/deployment.
5. Adapt pinned PikaOS image builder in scripts/iso.py; prepare-only mode for local inspection, privileged build only in disposable CI. Install pinned ARTCRAFT Flatpaks offline and validate final manifests.
6. Verify locally, record limitations, prepare source archive and .debs. Create/push to aalsabi/pearos when the repository exists and connector access is confirmed. Verify remote files and Actions status; inspect failed logs and fix supported failures.

Review focus: no overwrite of upstream /etc/os-release; no scripts installing on host; packages contain real payloads; signing failure cannot publish; dependency/Flatpak failures cannot be hidden; no unsupported claim of a boot-tested ISO.
