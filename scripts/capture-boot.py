#!/usr/bin/env python3
"""Capture a bounded UEFI VM boot for human review; never claims GUI acceptance."""
import argparse
import json
import os
from pathlib import Path
import shutil
import socket
import subprocess
import time

p=argparse.ArgumentParser(description=__doc__)
p.add_argument('--iso',type=Path,required=True)
p.add_argument('--out',type=Path,required=True)
p.add_argument('--seconds',type=int,default=300)
a=p.parse_args()
if not a.iso.is_file(): raise SystemExit('ISO file is missing')
if not 1<=a.seconds<=600: raise SystemExit('Boot observation must be bounded to 1–600 seconds')
a.out.mkdir(parents=True,exist_ok=True)
out=a.out.resolve(); monitor=out/'qmp.sock'
firmware=next((x for x in [Path('/usr/share/OVMF/OVMF_CODE_4M.fd'),Path('/usr/share/OVMF/OVMF_CODE.fd')] if x.is_file()),None)
if not firmware: raise SystemExit('OVMF UEFI firmware is missing')
kvm=os.access('/dev/kvm',os.R_OK|os.W_OK)
args=['qemu-system-x86_64','-machine','q35','-accel','kvm' if kvm else 'tcg,thread=multi','-cpu','host' if kvm else 'max','-m','4096','-smp','2','-bios',str(firmware),'-boot','d','-cdrom',str(a.iso.resolve()),'-display','none','-device','virtio-vga','-nic','none','-serial','file:'+str(out/'serial.log'),'-qmp','unix:'+str(monitor)+',server=on,wait=off','-no-reboot']
(out/'command.json').write_text(json.dumps(args,indent=2))
with (out/'qemu.log').open('w') as log:
    process=subprocess.Popen(args,stdout=log,stderr=subprocess.STDOUT)
    try:
        started=time.monotonic()
        while time.monotonic()-started<a.seconds:
            if process.poll() is not None: raise SystemExit('QEMU exited before boot observation completed; inspect qemu.log')
            time.sleep(max(0,min(5,a.seconds-(time.monotonic()-started))))
        with socket.socket(socket.AF_UNIX,socket.SOCK_STREAM) as connection:
            connection.settimeout(15); connection.connect(str(monitor))
            stream=connection.makefile('rwb',buffering=0)
            json.loads(stream.readline())
            def command(name,arguments=None):
                stream.write((json.dumps({'execute':name,**({'arguments':arguments} if arguments else {})})+'\n').encode())
                while True:
                    result=json.loads(stream.readline())
                    if 'error' in result: raise RuntimeError(result['error'])
                    if 'return' in result: return result['return']
            command('qmp_capabilities')
            (out/'vm-status.json').write_text(json.dumps(command('query-status'),indent=2))
            command('screendump',{'filename':str(out/'screen.ppm')})
            command('quit')
        process.wait(timeout=15)
        if not (out/'screen.ppm').is_file(): raise SystemExit('No VM screenshot produced')
        from PIL import Image
        Image.open(out/'screen.ppm').save(out/'screen.png')
        print('UEFI VM observation captured. Review screen.png; this is not automatic desktop/installer acceptance.')
    finally:
        if process.poll() is None:
            process.terminate()
            try: process.wait(timeout=10)
            except subprocess.TimeoutExpired: process.kill(); process.wait()
        monitor.unlink(missing_ok=True)
