#!/usr/bin/env python3
"""Collect actual NVIDIA payload facts inside the disposable image chroot."""
import argparse
import json
from pathlib import Path
import re
import shutil
import subprocess
MODULES={'nvidia','nvidia_modeset','nvidia_uvm','nvidia_drm'}

def initrd_modules(listing):
    names=re.findall(r'(?:^|/)(nvidia(?:[-_](?:modeset|uvm|drm))?)\.ko(?:\.(?:xz|zst|gz))?(?:\s|$)',listing,re.M)
    return sorted({name.replace('-','_') for name in names})

def validate(report,profile):
    def need(condition,message):
        if not condition:raise ValueError(message)
    kernel=profile['kernel_release'];version=profile['driver_version']
    need(report['kernel']==kernel,'Wrong selected NVIDIA kernel')
    need(set(report['kernels'])=={kernel},'Unexpected alternate boot kernel')
    for name,want in profile['packages'].items():need(report['packages'].get(name)==want,'Wrong package version: '+name)
    need(MODULES.issubset(report['modules']),'Missing installed NVIDIA module')
    for name in MODULES:
        module=report['modules'][name]
        need(module['vermagic'].split()[:1]==[kernel],'NVIDIA vermagic mismatch: '+name)
        need(bool(module['filename']),'No actual module file: '+name)
    need(report['modules']['nvidia']['version']==version,'Wrong actual NVIDIA driver branch/version')
    need(report['modules']['nvidia']['license']=='NVIDIA','Open kernel module is not compatible with MX250')
    need(MODULES.issubset(set(report['initrd_modules'])),'Missing NVIDIA module in actual initrd')
    need(report['egl_glx'],'Missing NVIDIA EGL/GLX userspace')
    need(report['smi_elf'],'Missing real nvidia-smi executable')
    need(report['nouveau_blacklisted'],'Nouveau must not race the proprietary driver')

def collect(profile):
    def cmd(*args):return subprocess.check_output(args,text=True).strip()
    kernel=profile['kernel_release'];modules={}
    for name in sorted(MODULES):
        modules[name]={field:cmd('modinfo','-k',kernel,'-F',field,name) for field in ['version','license','vermagic','filename']}
    listing=cmd('booster','ls','/boot/booster.img-'+kernel)
    initrd=initrd_modules(listing)
    libraries=cmd('ldconfig','-p');smi=shutil.which('nvidia-smi')
    report=dict(kernel=kernel,kernels=sorted(p.name.removeprefix('vmlinuz-') for p in Path('/boot').glob('vmlinuz-*')),
                packages={name:cmd('dpkg-query','-W','-f=${Version}',name) for name in profile['packages']},modules=modules,initrd_modules=initrd,
                egl_glx='libEGL_nvidia.so' in libraries and 'libGLX_nvidia.so' in libraries,
                smi_elf=bool(smi) and Path(smi).read_bytes()[:4]==b'\x7fELF',
                nouveau_blacklisted=bool(re.search(r'^blacklist\s+nouveau\s*$',cmd('modprobe','--showconfig'),re.M)),physical_gpu_tested=False)
    validate(report,profile);report['accepted']=True
    return report

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--profile',type=Path,required=True);p.add_argument('--out',type=Path,required=True);a=p.parse_args()
    report=collect(json.loads(a.profile.read_text()));a.out.write_text(json.dumps(report,indent=2));print(json.dumps(report,indent=2))
