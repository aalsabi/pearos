#!/usr/bin/env python3
"""Capture a bounded UEFI VM boot for human review; never claims GUI acceptance."""
import argparse
import hashlib
from boot_acceptance import keep_awake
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
p.add_argument('--diagnostic-kernel',action='store_true',help='Boot extracted kernel/initrd directly with serial logging; isolates rEFInd from kernel/root failures')
p.add_argument('--guest-journal',action='store_true',help='Use a transient guest service to print GDM/session journals to the guest console')
a=p.parse_args()
if a.guest_journal and not a.diagnostic_kernel: raise SystemExit('--guest-journal requires --diagnostic-kernel')
if not a.iso.is_file(): raise SystemExit('ISO file is missing')
if not 1<=a.seconds<=600: raise SystemExit('Boot observation must be bounded to 1–600 seconds')
a.out.mkdir(parents=True,exist_ok=True)
out=a.out.resolve(); monitor=out/'qmp.sock'
firmware=next(((code,varsfile) for code,varsfile in [
    (Path('/usr/share/OVMF/OVMF_CODE_4M.fd'),Path('/usr/share/OVMF/OVMF_VARS_4M.fd')),
    (Path('/usr/share/OVMF/OVMF_CODE.fd'),Path('/usr/share/OVMF/OVMF_VARS.fd'))
] if code.is_file() and varsfile.is_file()),None)
if not firmware: raise SystemExit('Matching OVMF UEFI CODE/VARS firmware is missing')
variables=out/'OVMF_VARS.fd'
shutil.copy(firmware[1],variables)
kvm=os.access('/dev/kvm',os.R_OK|os.W_OK)
(out/'observation.json').write_text(json.dumps({'iso':a.iso.name,'sha256':hashlib.file_digest(a.iso.open('rb'),'sha256').hexdigest(),'accelerator':'kvm' if kvm else 'tcg','diagnostic_kernel':a.diagnostic_kernel,'activity':'One-pixel pointer movement each minute','planned_keyboard_actions':[x for x in [{'seconds':120,'keys':['esc']},{'seconds':180,'keys':['alt','f4']}] if x['seconds']<=a.seconds]},indent=2))
args=['qemu-system-x86_64','-machine','q35','-accel','kvm' if kvm else 'tcg,thread=multi','-cpu','host' if kvm else 'max','-m','4096','-smp','2','-drive','if=pflash,format=raw,unit=0,readonly=on,file='+str(firmware[0]),'-drive','if=pflash,format=raw,unit=1,file='+str(variables),'-boot','d','-cdrom',str(a.iso.resolve()),'-display','none','-device','virtio-vga','-nic','none','-serial','file:'+str(out/'serial.log'),'-qmp','unix:'+str(monitor)+',server=on,wait=off','-no-reboot']
if a.diagnostic_kernel:
    from efi_boot import extract_efi_image,read_iso_label
    payload=out/'boot-payload';payload.mkdir()
    efi=extract_efi_image(a.iso.resolve(),payload/'efi.img')
    kernel=payload/'vmlinuz';initrd=payload/'initrd'
    for source,target in [('::EFI/VMLINUZ',kernel),('::EFI/INITRD',initrd)]:
        subprocess.run(['mcopy','-i',str(efi),source,str(target)],check=True)
    efi.unlink()
    label=read_iso_label(a.iso)
    # Diagnostic direct Linux boot bypasses the EFI loader. No image is modified.
    for value in ['if=pflash,format=raw,unit=0,readonly=on,file='+str(firmware[0]),'if=pflash,format=raw,unit=1,file='+str(variables)]:
        index=args.index(value);del args[index-1:index+1]
    index=args.index('-boot');del args[index:index+2]
    args+=['-kernel',str(kernel),'-initrd',str(initrd),'-append',f'boot=live booster.loadcdrom booster.skiproot ISO_LABEL_NAME="{label}" VTOY_ISO_NAME="{a.iso.name}" console=tty0 console=ttyS0,115200n8 loglevel=7 ignore_loglevel rd.debug systemd.log_target=console']
    if a.guest_journal:
        guest_script='exec >/dev/console 2>&1; systemctl start graphical.target --no-block; sleep 90; echo PEAROS_GUEST_JOURNAL; systemctl status gdm.service --no-pager; journalctl -b -u gdm.service --no-pager -n 100; loginctl list-sessions --no-pager; journalctl -b --no-pager -n 240'
        run_command="/bin/sh -c '"+guest_script+"'"
        args[-1]+=' systemd.mask=serial-getty@ttyS0.service systemd.run="'+run_command+'" systemd.run_success_action=none systemd.run_failure_action=none'
(out/'command.json').write_text(json.dumps(args,indent=2))
with (out/'qemu.log').open('w') as log:
    process=subprocess.Popen(args,stdout=log,stderr=subprocess.STDOUT)
    try:
        started=time.monotonic()
        while not monitor.exists():
            if process.poll() is not None or time.monotonic()-started>15:
                raise SystemExit('QEMU monitor did not start; inspect qemu.log')
            time.sleep(0.2)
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
            from PIL import Image
            last_input=0
            for seconds in sorted(set([x for x in list(range(5,46))+[120,180,210,a.seconds] if x<=a.seconds])):
                while time.monotonic()-started<seconds:
                    if process.poll() is not None:
                        raise SystemExit('QEMU exited before boot observation completed; inspect qemu.log')
                    last_input=keep_awake(command,time.monotonic()-started,last_input)
                    time.sleep(max(0,min(5,seconds-(time.monotonic()-started))))
                ppm=out/f'screen-{seconds:03}.ppm'
                command('screendump',{'filename':str(ppm)})
                Image.open(ppm).save(ppm.with_suffix('.png'))
                print(f'Captured boot frame at {seconds}s',flush=True)
                if seconds==120:command('send-key',{'keys':[{'type':'qcode','data':'esc'}]})
                if seconds==180:command('send-key',{'keys':[{'type':'qcode','data':'alt'},{'type':'qcode','data':'f4'}]})
            (out/'vm-status.json').write_text(json.dumps(command('query-status'),indent=2))
            command('screendump',{'filename':str(out/'screen.ppm')})
            command('quit')
        process.wait(timeout=15)
        if not (out/'screen.ppm').is_file(): raise SystemExit('No VM screenshot produced')
        from PIL import Image
        Image.open(out/'screen.ppm').save(out/'screen.png')
        print('VM observation captured. Review screen.png and serial.log; this is not automatic desktop/installer acceptance.')
    finally:
        if process.poll() is None:
            process.terminate()
            try: process.wait(timeout=10)
            except subprocess.TimeoutExpired: process.kill(); process.wait()
        monitor.unlink(missing_ok=True)
        if a.diagnostic_kernel: shutil.rmtree(out/'boot-payload',ignore_errors=True)
