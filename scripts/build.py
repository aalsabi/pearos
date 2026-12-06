#!/usr/bin/env python3
"""Build native overlay packages without installing anything on the builder."""
import argparse
import hashlib
import json
import tarfile
import os
from pathlib import Path
import shutil
import subprocess
import tempfile

ROOT = Path(__file__).resolve().parents[1]
VERSION = (ROOT/'VERSION').read_text().strip()
EPOCH = 1796515200

def call(*args, **kwargs):
    subprocess.run(args, check=True, **kwargs)

def put(root, path, text, mode=0o644):
    dest = root/path
    dest.parent.mkdir(parents=True, exist_ok=True)
    dest.write_text(text)
    dest.chmod(mode)

def package(name, stage, out, depends, description, license_file=None):
    docs = stage/'usr/share/doc'/name
    docs.mkdir(parents=True, exist_ok=True)
    shutil.copy(license_file or ROOT/'LICENSE', docs/'copyright')
    put(stage, 'DEBIAN/control', f'''Package: {name}
Version: {VERSION}
Architecture: all
Maintainer: PearOS Project <aalsabi@users.noreply.github.com>
Section: {'metapackages' if name == 'pearos-desktop' else 'gnome'}
Priority: optional
Depends: {depends}
Description: {description}
''')
    if name == 'pearos-settings':
        put(stage, 'DEBIAN/postinst', '#!/bin/sh\nset -e\nif [ "$1" = configure ]; then\n glib-compile-schemas /usr/share/glib-2.0/schemas\n dconf update\nfi\n', 0o755)
        put(stage, 'DEBIAN/postrm', '#!/bin/sh\nset -e\nif command -v glib-compile-schemas >/dev/null; then glib-compile-schemas /usr/share/glib-2.0/schemas; fi\nif command -v dconf >/dev/null; then dconf update; fi\n', 0o755)
        put(stage, 'DEBIAN/conffiles', '/etc/dconf/profile/user\n/etc/dconf/db/local.d/90-pearos\n')
    # dpkg-deb does not normalize all filesystem mtimes by itself.
    for path in sorted(stage.rglob('*'), reverse=True):
        if not path.is_symlink():
            path.chmod(0o755 if path.is_dir() or path.stat().st_mode & 0o111 else 0o644)
        os.utime(path, (EPOCH, EPOCH), follow_symlinks=False)
    stage.chmod(0o755)
    os.utime(stage, (EPOCH, EPOCH))
    call('dpkg-deb', '--root-owner-group', '-Zxz', '--build', str(stage), str(out/f'{name}_{VERSION}_all.deb'), env={**os.environ, 'SOURCE_DATE_EPOCH':str(EPOCH)})

def build(out):
    out = out.resolve()
    out.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory() as tmp:
        tmp = Path(tmp)
        lock=json.loads((ROOT/'upstream.lock.json').read_text())
        sources=tmp/'sources'
        sources.mkdir()
        for key in ['orbit','dock']:
            archive=ROOT/lock[key]['source_archive']
            if hashlib.sha256(archive.read_bytes()).hexdigest()!=lock[key]['source_sha256']:
                raise SystemExit('Vendor source SHA256 mismatch: '+key)
            with tarfile.open(archive) as source:
                source.extractall(sources,filter='data')
        for name, deps, desc in [
            ('pearos-archive-keyring','apt, ca-certificates','PearOS public archive key and signed APT source configuration'),
            ('pearos-branding','plymouth, plymouth-label','Original PearOS wallpaper, logo and Plymouth theme'),
            ('pearos-settings','dconf-cli, libglib2.0-bin, gsettings-desktop-schemas, gnome-shell (>= 48), gnome-shell (<< 52), pearos-branding, pearos-orbit, pearos-dock','PearOS GNOME defaults and Shell appearance'),
            ('pearos-orbit','python3, python3-gi, python3-dbus, gir1.2-gtk-3.0, appmenu-gtk3-module, gnome-shell (>= 48), gnome-shell (<< 52)','Orbit global menu extension and companion daemon'),
            ('pearos-dock','gnome-shell (>= 48), gnome-shell (<< 52), gir1.2-gmenu-3.0','Pinned Dash to Dock extension for PearOS'),
            ('pearos-desktop','pearos-archive-keyring, pika-baseos, pika-sources, kernel-pika, gnome-shell (>= 48), gnome-shell (<< 52), gnome-session, gdm3, nautilus, gnome-control-center, gnome-software, gnome-software-plugin-flatpak, flatpak, xdg-desktop-portal-gnome, network-manager, pearos-settings','PearOS native desktop dependency metapackage\n This metapackage selects real native components; ARTCRAFT is provisioned\n separately as pinned upstream Flatpaks by the ISO build.')]:
            stage = tmp/name
            stage.mkdir()
            license_file = None
            payload = ROOT/'packages'/name
            if payload.exists():
                shutil.copytree(payload, stage, dirs_exist_ok=True)
            if name == 'pearos-archive-keyring':
                dest=stage/'usr/share/keyrings'
                dest.mkdir(parents=True,exist_ok=True)
                shutil.copy(ROOT/'keys/pearos-archive-keyring.gpg',dest/'pearos-archive-keyring.gpg')
                put(stage,'etc/apt/sources.list.d/pearos.sources','Types: deb\nURIs: https://aalsabi.github.io/pearos/\nSuites: pearos\nComponents: main\nArchitectures: amd64\nSigned-By: /usr/share/keyrings/pearos-archive-keyring.gpg\n')
                put(stage,'DEBIAN/conffiles','/etc/apt/sources.list.d/pearos.sources\n')
            elif name == 'pearos-orbit':
                src = sources/'orbit'
                ext = stage/'usr/share/gnome-shell/extensions/global-menu@unmade.space'
                shutil.copytree(src/'global-menu@unmade.space', ext)
                call('glib-compile-schemas', '--strict', str(ext/'schemas'))
                shutil.copytree(src/'globalmenu', stage/'usr/lib/python3/dist-packages/globalmenu')
                for binary, module in [('global-menu','run'),('global-menu-hud','inithud')]:
                    put(stage,'usr/bin/'+binary, f'#!/usr/bin/python3\nfrom globalmenu.{module} import main\nmain()\n',0o755)
                shutil.copytree(src/'data',stage/'usr/share/doc/pearos-orbit/upstream-data')
                put(stage,'usr/lib/environment.d/60-global-menu-gtk-module.conf',(src/'data/60-global-menu-gtk-module.conf').read_text())
                (stage/'usr/share/applications').mkdir(parents=True,exist_ok=True)
                shutil.copy(src/'global-menu-hud.desktop',stage/'usr/share/applications/global-menu-hud.desktop')
                # Keep Corresponding Source alongside binary artifacts, not just a link.
                license_file=src/'LICENSE.txt'
            elif name == 'pearos-dock':
                src = tmp/'dock-source'
                shutil.copytree(sources/'dash-to-dock',src)
                call('make','_build','VERSION=111',cwd=src)
                ext=stage/'usr/share/gnome-shell/extensions/dash-to-dock@micxgx.gmail.com'
                shutil.copytree(src/'_build',ext)
                call('glib-compile-schemas','--strict',str(ext/'schemas'))
                license_file=src/'COPYING'
            package(name,stage,out,deps,desc,license_file)

if __name__ == '__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--out',type=Path,default=ROOT/'dist/debs')
    build(parser.parse_args().out)
