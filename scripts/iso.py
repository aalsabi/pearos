#!/usr/bin/env python3
"""Prepare a pinned PikaOS GNOME builder, or build on disposable Actions only."""
import argparse
import json
import os
from pathlib import Path
import shutil
import subprocess

ROOT=Path(__file__).resolve().parents[1]

def run(*a,**kw): subprocess.run(a,check=True,**kw)

def prepare(out,upstream=None,variant="standard"):
    if variant not in {"standard","nvidia-mx250"}:raise ValueError("Unknown graphics variant")
    out=out.resolve()
    if out.exists(): raise SystemExit('Use a new ISO staging directory')
    lock=json.loads((ROOT/'upstream.lock.json').read_text())['pika_iso']
    if upstream:
        head=subprocess.check_output(['git','-C',str(upstream),'rev-parse','HEAD'],text=True).strip()
        if head!=lock['commit']: raise SystemExit('PikaOS builder commit does not match lock')
        shutil.copytree(upstream,out,ignore=shutil.ignore_patterns('.git'))
    else:
        run('git','clone',lock['repository'],str(out))
        run('git','checkout','--detach',lock['commit'],cwd=out)
    profile=None
    if variant=='nvidia-mx250':
        profile=json.loads((ROOT/'iso/nvidia-mx250.json').read_text())
        shutil.copytree(out/'nvidia-enablement',out,dirs_exist_ok=True)
        (out/'graphics-profile.json').write_text(json.dumps(profile,indent=2))
        targets=[name+'='+version for name,version in profile['packages'].items()]
        (out/'hooks/3-install-nvidia-driver.chroot').write_text('#!/bin/bash\nset -euo pipefail\nexport DEBIAN_FRONTEND=noninteractive\napt-get install -y --no-install-recommends '+ ' '.join(targets)+'\n')
        (out/'hooks/3-install-nvidia-driver.chroot').chmod(0o755)
        script=out/'chroot_scripts/0-chroot.sh';text=script.read_text()
        old='apt-get install kernel-pika  ';assert text.count(old)==1,'Upstream kernel install changed'
        text=text.replace(old,'apt-get install kernel-pika-legacy='+profile['packages']['kernel-pika-legacy']+'  ');script.write_text(text)
    info=out/'info.sh'
    version=(ROOT/'VERSION').read_text().strip()
    info.write_text(info.read_text().replace('#DISTNAME#','PearOS-NVIDIA-580' if profile else 'PearOS').replace('#ARCH#','amd64-v3').replace('#IS_ISO_NVIDIA#','true' if profile else 'false').replace('export ISO_RELEASE="4.0"',f'export ISO_RELEASE="{version}"'))
    (out/'live-lists/1-desktop.list').write_text('gnome-shell\ngnome-session\ngdm3\nnautilus\ngnome-control-center\ngnome-software\ngnome-software-plugin-flatpak\nflatpak\nxdg-desktop-portal-gnome\n')
    # Own final provisioning; no PikaOS desktop metapackage with competing defaults.
    hook=out/'hooks/90-pearos.chroot'
    shutil.copy(ROOT/'iso/90-pearos.chroot',hook); hook.chmod(0o755)
    shutil.copy(ROOT/'iso/5-add-autologin.chroot',out/'hooks/5-add-autologin.chroot')
    (out/'hooks/5-add-autologin.chroot').chmod(0o755)
    # Remove the earlier Plymouth initramfs hook: final PearOS hook performs it once.
    (out/'hooks/4-booster-setup.chroot').unlink()
    # This optional Pika layout hook requires pika-gnome-layouts, which our
    # explicit desktop selection intentionally does not install.
    (out/'hooks/0-color-papirus.chroot').unlink()
    build=out/'build.sh'
    text=build.read_text()
    marker='# Generate Squashfs image'
    if text.count(marker)!=1: raise SystemExit('Upstream builder layout changed')
    text=text.replace(marker,'''# The rolling archive may have advanced beyond info.sh's kernel.
mkdir -p output
if [ "$ISO_NVIDIA" = true ]; then
ISO_KERNEL=$(cat "$ROOTFS_PATH/usr/share/pearos/nvidia-kernel-release")
cp "$ROOTFS_PATH/var/log/pearos-nvidia-validation.json" output/
else
ISO_KERNEL=$(find "$ROOTFS_PATH/boot" -maxdepth 1 -name 'vmlinuz-*-pikaos*' -printf '%f\\n' | sort -V | tail -1)
ISO_KERNEL=${ISO_KERNEL#vmlinuz-}
fi
test -n "$ISO_KERNEL"
test -f "$ROOTFS_PATH/boot/booster.img-$ISO_KERNEL"
# Record the actual inputs used by this non-reproducible rolling base.
mkdir -p output
cp "$ROOTFS_PATH/var/log/pearos-package-manifest.txt" output/
cp "$ROOTFS_PATH/var/log/pearos-flatpak-manifest.txt" output/
'''+marker)
    # Development images use a practical compression level; upstream's 22
    # spends substantial CI time on the same payload without affecting boot.
    text=text.replace('-Xcompression-level 22','-Xcompression-level 15')
    build.write_text(text)
    # Boot strings are visible branding; technical kernel arguments stay intact.
    for path in [out/'data/refind/EFI/boot/refind.conf',out/'data/refind/refind_linux.conf']:
        path.write_text(path.read_text().replace('PikaOS','PearOS').replace('modules_load=nvidia ',''))
    return out

def build(out,variant="standard"):
    if os.environ.get('GITHUB_ACTIONS')!='true' or os.geteuid()!=0:
        raise SystemExit('ISO mutation is allowed only on disposable GitHub Actions workers as root')
    # All inputs must exist before privileged work begins.
    debs=list((ROOT/'dist/debs').glob('*.deb'))
    if len(debs)!=7: raise SystemExit('Build seven native packages first')
    bundles=ROOT/'.cache/artcraft'
    if len(list(bundles.glob('*.flatpak')))!=4: raise SystemExit('Fetch four verified ARTCRAFT bundles first')
    prepare(out,variant=variant)
    # Use OCI export, avoiding upstream image-mount assumptions in nested containers.
    image='git.pika-os.com/repo-tools/docker-images/pikaos-base:nestv3'
    run('podman','--storage-driver=vfs','pull',image)
    details=subprocess.check_output(['podman','--storage-driver=vfs','image','inspect',image],text=True)
    (out/'base-image-inspect.json').write_text(details)
    run('podman','--storage-driver=vfs','create','--name','pearos-base',image)
    archive=out/'rootfs.tar'
    run('podman','--storage-driver=vfs','export','-o',str(archive),'pearos-base')
    rootfs=out/'LIVE_BOOT/rootfs'; rootfs.mkdir(parents=True)
    run('tar','-xf',str(archive),'-C',str(rootfs)); archive.unlink()
    (out/'LIVE_BOOT/data/live').mkdir(parents=True)
    # Same Docker-only exclusions as the pinned upstream rootfs script.
    for folder,pattern in [('etc/apt/preferences.d','*docker*'),('etc/apt/apt.conf.d','*docker*'),('etc/dpkg/dpkg.cfg.d','*docker*')]:
        for path in (rootfs/folder).glob(pattern): path.unlink()
    (rootfs/'etc/hostname').write_text('pearos\n')
    (rootfs/'etc/hosts').write_text('127.0.0.1 localhost\n127.0.1.1 pearos\n::1 localhost ip6-localhost ip6-loopback\n')
    # Preserve inherited repositories and keys, never replace them with Debian mirrors.
    payload=rootfs/'pearos-payload'; payload.mkdir()
    shutil.copytree(ROOT/'dist/debs',payload/'debs')
    shutil.copytree(bundles,payload/'flatpaks')
    shutil.copy(ROOT/'upstream.lock.json',payload/'upstream.lock.json')
    if variant=='nvidia-mx250':
        shutil.copy(out/'graphics-profile.json',payload/'graphics-profile.json')
        shutil.copy(ROOT/'scripts/verify-nvidia.py',payload/'verify-nvidia.py')
    try:
        run('bash','build.sh',cwd=out)
    finally:
        # Build failure must not leave bind mounts on a persistent runner.
        for name in ['sys','proc','run','dev']:
            mount=rootfs/name
            if os.path.ismount(mount): run('umount','-l',str(mount))
        run('podman','--storage-driver=vfs','rm','pearos-base')
    for iso in (out/'output').glob('*.iso'):
        result=subprocess.check_output(['sha256sum',str(iso)],text=True)
        iso.with_suffix('.sha256').write_text(result)

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--build',action='store_true'); p.add_argument('--out',type=Path,default=ROOT/'build/iso')
    p.add_argument('--upstream',type=Path,help='Existing locked PikaOS checkout for preparation only')
    p.add_argument('--variant',choices=['standard','nvidia-mx250'],default='standard')
    a=p.parse_args()
    if a.build: build(a.out,a.variant)
    else: prepare(a.out,a.upstream,a.variant)
