# Upstream evidence — checked 2026-12-06

The authenticated GitHub account is `aalsabi`. Existing accessible projects were `aalsabi/nexos` (public Debian sid GNOME/gaming scaffolding, not a working PearOS release) and `NexOS-Project/OryxOS` (private earlier assets/installer). No private source has been copied into this public project. The user created and authorized `aalsabi/pearos` for publication.

## ARTCRAFT

Upstream provides real Linux x86_64 Flatpak bundles for the four office/document components below. Each source tree declares `MIT OR Apache-2.0`; both license texts are retained under `licenses/<component>/`. Those licenses permit redistribution subject to their notice terms. This checks the upstream declarations, not every bundled dependency/font nor trademark clearance. Before a production redistribution, retain/audit packaged third-party notices and verify document interoperability, stability, Wayland rendering and accessibility. No claim is made that these applications cover every Microsoft Office feature. No replacement office suite is silently selected.

All four pinned bundles were actually downloaded and matched the GitHub release asset SHA256 values. Their embedded identities target `ai.storyteller.<component>` and the Freedesktop platform. The bundles were also imported into an isolated OSTree repository: all four contain their correct app IDs, Freedesktop 25.08 runtime metadata, and nonempty ELF executables. Nothing was installed or executed on the host. GUI runtime and real file open/save tests remain separate.

| Component | Role | Release | Source commit | Bundle SHA256 |
| --- | --- | --- | --- | --- |
| [wordcraft](https://github.com/storytold/wordcraft) | Word processing | v0.20.1 | `f2e6403b9cf5284ea13101187aa365842a438f8e` | `495a0bba6ec761ceeadedd9976af5a40ea06e07f3f27b28f4651d81ecb1c6e50` |
| [gridcraft](https://github.com/storytold/gridcraft) | Spreadsheets | v0.20.0 | `fc9fd456b70041e7beced6d295085b83349c3ea3` | `6228f93d8452f2d52fa341d05c85747ae16d5997c8328a1dd1d05dbdf028ff8c` |
| [deckcraft](https://github.com/storytold/deckcraft) | Presentations | v0.20.0 | `99f845c691382f9d6e38d224cd19b617ac49096d` | `93906bcdf242472a8744e8a1e88e8e963a4545cf7b2c532a1d1acd22912e8297` |
| [pdfcraft](https://github.com/storytold/pdfcraft) | PDF documents | v0.23.2 | `1955e5635f37405e001a086eb00f06762d3296a7` | `ca9def9327b0ea24760aec2af06dab297b278bc245cad43026eb4b2a476a6475` |

## Native desktop and base

- [orbit](https://github.com/Unmade760/orbit-global-menu), commit `317fb41604d0295b2dda0a9d0f94e5b7e3c9d7af`.
- [dock](https://github.com/micheleg/dash-to-dock), commit `caca270591e26f5f300a90d94a0c688a48c8a81e`.
- [pika_iso](https://git.pika-os.com/images/live-iso-gnome.git), commit `fd6016180dd32145605525fe6e8e54668e584d32`.
- [pika_sources](https://git.pika-os.com/general-packages/pika-sources.git), commit `860606515bb9f90a809e22a9178acd9b5c697866`.
- [pika_baseos](https://git.pika-os.com/meta-packages/pika-baseos.git), commit `d0d8807187500c0bec92339814d0650aa5d33dd0`.
- [pika_gnome](https://git.pika-os.com/gnome-packages/pika-gnome-desktop.git), commit `31084f99be66fab0a2cd91d40e53a4ac48a63e4c`.

Orbit is GPL-3.0; Dash to Dock is GPL-2.0-or-later. Full source snapshots, licensing, translations and schemas are preserved as verified `vendor/*.tar.xz` archives and included in the source artifact. PearOS glue/artwork is GPL-3.0. Orbit supports GNOME Shell 48–51 and starts its companion daemon itself. It uses real exported D-Bus menus where available, otherwise curated shortcuts or generic menus. ARTCRAFT is not assumed to export native menus; that integration requires runtime testing.

PikaOS official website links its Gitea and describes Debian Sid, optimized x86-64-v3 packages, custom kernel and GNOME edition. The pinned GNOME builder uses a rolling `nestv3` OCI base. The OCI tag is not immutable: successful ISO CI records the actual resolved digest. A direct unauthenticated registry manifest request from this development environment returned HTTP 403; CI must establish whether the base is anonymously accessible there. No registry credentials are invented or borrowed from previous projects.

Technical `ID` values, repositories, signing keys and kernel names are not rewritten. The live username `pikaos` remains because the upstream installer depends on it. PearOS replaces the inherited autologin hook with GDM-only setup. Required Qt libraries are not equated with installing KDE; the policy rejects Plasma, KWin, SDDM and competing office frontends.
