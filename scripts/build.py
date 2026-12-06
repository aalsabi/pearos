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
    arch='amd64' if name=='pearos-boot' else 'all'
    put(stage, 'DEBIAN/control', f'''Package: {name}
Version: {VERSION}
Architecture: {arch}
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
    call('dpkg-deb', '--root-owner-group', '-Zxz', '--build', str(stage), str(out/f'{name}_{VERSION}_{arch}.deb'), env={**os.environ, 'SOURCE_DATE_EPOCH':str(EPOCH)})

def boot_notices(stage,source,go,env):
    text=subprocess.check_output([go,'list','-buildvcs=false','-deps','-f','{{if .Module}}{{.Module.Path}}|{{.Module.Version}}|{{.Module.Dir}}{{end}}','./init'],cwd=source,env=env,text=True)
    modules={}
    for line in text.splitlines():
        if not line.strip():continue
        name,version,folder=line.split('|')
        modules[name]=(version or 'pinned-source',Path(folder))
    goroot=Path(subprocess.check_output([go,'env','GOROOT'],cwd=source,env=env,text=True).strip())
    version=subprocess.check_output([go,'env','GOVERSION'],cwd=source,env=env,text=True).strip()
    modules['Go runtime and bundled vendor notices']=(version,goroot)
    dest=stage/'usr/share/doc/pearos-boot/third-party';manifest=[]
    for name,(version,folder) in sorted(modules.items()):
        runtime=folder==goroot
        files=[]
        candidates=(goroot/'src/vendor').rglob('*') if runtime else folder.iterdir()
        files.extend((str(f.relative_to(folder)),f) for f in candidates if f.is_file() and f.name.lower().startswith(('license','licence','notice','copying','copyright','patents')))
        if runtime:
            canonical=ROOT/'licenses/go/LICENSE'
            expected=json.loads((ROOT/'upstream.lock.json').read_text())['go_toolchain']
            if version!=expected['version']:raise SystemExit('Use the pinned Go toolchain '+expected['version'])
            if hashlib.sha256(canonical.read_bytes()).hexdigest()!=expected['license_sha256']:raise SystemExit('Go license SHA256 mismatch')
            files.append(('LICENSE',canonical))
            if (goroot/'PATENTS').is_file():files.append(('PATENTS',goroot/'PATENTS'))
        if not files:raise SystemExit('Missing native dependency license: '+name)
        record={'module':name,'version':version,'licenses':[]}
        prefix=name.replace('/','__').replace(' ','_')+'@'+version
        for relative_name,f in sorted(set(files)):
            relative=Path(prefix)/relative_name;target=dest/relative;target.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(f,target)
            record['licenses'].append({'path':str(relative),'sha256':hashlib.sha256(f.read_bytes()).hexdigest()})
        manifest.append(record)
    put(stage,'usr/share/doc/pearos-boot/third-party/manifest.json',json.dumps(manifest,indent=2)+'\n')
    shutil.copy(ROOT/'LICENSE',stage/'usr/share/doc/pearos-boot/PearOS-integration-LICENSE')
    shutil.copy(ROOT/'licenses/booster/PEAROS-CHANGES',stage/'usr/share/doc/pearos-boot/PearOS-changes-MIT')

def build(out):
    out = out.resolve()
    out.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory() as tmp:
        tmp = Path(tmp)
        lock=json.loads((ROOT/'upstream.lock.json').read_text())
        sources=tmp/'sources'
        sources.mkdir()
        for key in ['orbit','dock','booster']:
            archive=ROOT/lock[key]['source_archive']
            if hashlib.sha256(archive.read_bytes()).hexdigest()!=lock[key]['source_sha256']:
                raise SystemExit('Vendor source SHA256 mismatch: '+key)
            with tarfile.open(archive) as source:
                source.extractall(sources,filter='data')
        boot_src=sources/'booster'
        call('patch','--batch','--fuzz=0','-p1','-i',str(ROOT/lock['booster']['patch']),cwd=boot_src)
        shutil.copy(ROOT/'tests/upstream/booster_plymouth_args_test.go',boot_src/'init/pearos_plymouth_test.go')
        go=os.environ.get('PEAROS_GO','go')
        cache=ROOT/'.cache';cache.mkdir(exist_ok=True)
        gotmp=cache/'go-tmp';gotmp.mkdir(exist_ok=True)
        goenv={**os.environ,'CGO_ENABLED':'0','GOOS':'linux','GOARCH':'amd64','GOAMD64':'v1','GOTOOLCHAIN':'local',
               'GOPATH':os.environ.get('GOPATH',str(cache/'go-path')),'GOCACHE':os.environ.get('GOCACHE',str(cache/'go-build')),'GOTMPDIR':str(gotmp)}
        call(go,'test','./init','-run','^TestPlymouth','-count=1',cwd=boot_src,env=goenv)
        boot_binary=tmp/'booster-init'
        call(go,'build','-trimpath','-buildvcs=false','-ldflags=-s -w','-o',str(boot_binary),'./init',cwd=boot_src,env=goenv)
        for name, deps, desc in [
            ('pearos-archive-keyring','apt, ca-certificates','PearOS public archive key and signed APT source configuration'),
            ('pearos-boot','booster (>= 0.12.1), booster (<< 0.13), plymouth, gdm3','Corrected native Booster init and deterministic Plymouth to GDM handoff'),
            ('pearos-branding','plymouth, plymouth-label','Original PearOS wallpaper, logo and Plymouth theme'),
            ('pearos-settings','dconf-cli, libglib2.0-bin, gsettings-desktop-schemas, gnome-shell (>= 48), gnome-shell (<< 52), pearos-branding, pearos-orbit, pearos-dock','PearOS GNOME defaults and Shell appearance'),
            ('pearos-orbit','python3, python3-gi, python3-dbus, gir1.2-gtk-3.0, appmenu-gtk3-module, gnome-shell (>= 48), gnome-shell (<< 52)','Orbit global menu extension and companion daemon'),
            ('pearos-dock','gnome-shell (>= 48), gnome-shell (<< 52), gir1.2-gmenu-3.0','Pinned Dash to Dock extension for PearOS'),
            ('pearos-desktop','pearos-archive-keyring, pearos-boot, pika-baseos, pika-sources, kernel-pika, gnome-shell (>= 48), gnome-shell (<< 52), gnome-session, gdm3, nautilus, gnome-control-center, gnome-software, gnome-software-plugin-flatpak, flatpak, xdg-desktop-portal-gnome, network-manager, pearos-settings','PearOS native desktop dependency metapackage\n This metapackage selects real native components; ARTCRAFT is provisioned\n separately as pinned upstream Flatpaks by the ISO build.')]:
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
            elif name == 'pearos-boot':
                dest=stage/'usr/lib/booster';dest.mkdir(parents=True,exist_ok=True)
                shutil.copy(boot_binary,dest/'init');(dest/'init').chmod(0o755)
                license_file=ROOT/'licenses/booster/LICENSE'
                boot_notices(stage,boot_src,go,goenv)
                put(stage,'usr/share/doc/pearos-boot/upstream.json',json.dumps(lock['booster'],indent=2)+'\n')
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
