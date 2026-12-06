#!/usr/bin/env python3
"""Boot a diagnostic copy via UEFI; reject black frames, inactive users and crashes.

Only the copy's EFI command line gains a temporary, read-only serial probe. The
input ISO, kernel, initrd and root filesystem are never modified. No host mount,
package installation, network interface or writable host share is used.
"""
import argparse
import base64
import hashlib
import json
import os
from pathlib import Path
import re
import select
import shutil
import socket
import struct
import subprocess
import time
import uuid
import zlib

ROOT=Path(__file__).resolve().parents[1]
EXTENSIONS={'desktop@pearos.local','global-menu@unmade.space','dash-to-dock@micxgx.gmail.com'}

def assess_probe(p):
    checks={'active Wayland user':p.get('active') is True and p.get('type')=='wayland',
            'foreground VT':p.get('foreground') is True,'GDM running':p.get('gdm') is True,
            'one live Shell':str(p.get('shell_pid','')).isdigit(),
            'three active extensions':EXTENSIONS.issubset(set(p.get('extensions',[]))),
            'no guest crash':p.get('crash') is False}
    failures=[k for k,v in checks.items() if not v]
    return {'accepted':not failures,'failures':failures}

def assess_observation(probes,frames,seconds):
    since=None;pid=None;previous=None;crash=False
    for p in probes:
        now=p['host_seconds'];crash=crash or p.get('crash',False)
        if assess_probe(p)['accepted']:
            if pid!=p['shell_pid'] or previous is None or now-previous>20:since=now;pid=p['shell_pid']
        else:since=None;pid=None
        previous=now
    fresh=bool(probes) and seconds-probes[-1]['host_seconds']<=20
    stable=since is not None and probes[-1]['host_seconds']-since>=30
    desktop=bool(frames) and frames[-1]['desktop_like'] and bool(probes) and assess_probe(probes[-1])['accepted']
    animation={}
    for f in frames:
        if f.get('logo'):animation.setdefault(f['geometry'],[]).append(f)
    motion=any(len({f['bar_hash'] for f in seq})>=2 and max(f['bar_span'] for f in seq)-min(f['bar_span'] for f in seq)>=3 for seq in animation.values())
    return dict(accepted=bool(fresh and stable and desktop and motion and not crash),fresh_probe=fresh,stable_user=stable,desktop_frame=desktop,animated_boot=motion,guest_crash=crash,probe_count=len(probes),observed_seconds=seconds)

def pixels(image):
    return image.get_flattened_data() if hasattr(image,'get_flattened_data') else image.getdata()

def frame_metrics(path):
    from PIL import Image,ImageStat
    im=Image.open(path).convert('RGB');small=im.resize((160,100))
    values=list(pixels(small));blue=sum(b>50 and b>r*1.2 and b>g*1.06 for r,g,b in values)/len(values)
    variation=sum(ImageStat.Stat(small).stddev)
    return {'desktop_like':blue>.02 and variation>25,'blue_fraction':blue,'variation':variation}

def logo_metrics(path):
    from PIL import Image
    im=Image.open(path).convert('RGB');w,h=im.size;scale=max(1,h/1080);size=round(112*scale)
    template=Image.open(ROOT/'packages/pearos-branding/usr/share/plymouth/themes/pearos/boot-logo.png').convert('RGBA').resize((size,size))
    x=round(w/2-size/2);y=round(h*.42-size/2);crop=im.crop((x,y,x+size,y+size))
    pairs=list(zip(pixels(template.getchannel('A')),pixels(crop)));mask=[rgb for alpha,rgb in pairs if alpha>220]
    white=sum(min(rgb)>120 for rgb in mask)/max(1,len(mask))
    dark=all(max(im.getpixel(p))<32 for p in [(0,0),(w-1,0),(0,h-1),(w-1,h-1)])
    bx=round(w/2-120*scale);by=round(y+size+42*scale);bw=round(240*scale);bh=max(1,round(5*scale))
    bar=im.crop((bx,by,bx+bw,by+bh));lit=[xx for yy in range(bh) for xx in range(bw) if min(bar.getpixel((xx,yy)))>170]
    return {'logo':white>.8 and dark,'geometry':f'{w}x{h}','bar_span':max(lit,default=-1)+1,'bar_hash':hashlib.sha256(bar.tobytes()).hexdigest()}

# This program runs only inside the disposable guest. It does not activate an
# inactive session or change GDM/settings to make a failing image pass.
GUEST_PROGRAM=r'''import subprocess as s,json,time,pwd,pathlib
out=open('/dev/ttyS0','w',buffering=1)
u=pwd.getpwnam('pikaos').pw_uid
def cmd(a):
 try:return s.check_output(a,stderr=s.DEVNULL,text=True,timeout=4).strip()
 except Exception as e:
  if 'busctl' in a:print('PEAROS_QUERY_ERROR '+type(e).__name__,file=out)
  return ''
s.run(['systemctl','start','graphical.target','--no-block'],check=True)
env=['runuser','-u','pikaos','--','env','LC_ALL=C','XDG_RUNTIME_DIR=/run/user/'+str(u),'DBUS_SESSION_BUS_ADDRESS=unix:path=/run/user/'+str(u)+'/bus']
reported=False
while True:
 p={}
 for line in cmd(['loginctl','list-sessions','--no-legend','--no-pager']).splitlines():
  a=line.split()
  if len(a)>2 and a[2]=='pikaos':
   q=dict(x.split('=',1) for x in cmd(['loginctl','show-session',a[0],'-p','Type','-p','Active','-p','VTNr']).splitlines() if '=' in x)
   if q.get('Type')=='wayland':p=q;break
 ext=[]
 if p.get('Active')=='yes' and cmd(env+['systemctl','--user','is-active','org.gnome.Shell@user.service'])=='active':
  try:
   data=json.loads(cmd(env+['busctl','--user','--auto-start=no','--json=short','call','org.gnome.Shell','/org/gnome/Shell','org.gnome.Shell.Extensions','ListExtensions']))['data'][0]
   ext=[e for e in ['desktop@pearos.local','global-menu@unmade.space','dash-to-dock@micxgx.gmail.com'] if data.get(e,{}).get('state')=={'type':'d','data':1}]
  except Exception:pass
 d=dict(active=p.get('Active')=='yes',type=p.get('Type',''),foreground=pathlib.Path('/sys/class/tty/tty0/active').read_text().strip()=='tty'+p.get('VTNr',''),gdm=cmd(['systemctl','is-active','gdm.service'])=='active',shell_pid=cmd(['pgrep','-u',str(u),'-x','gnome-shell']),extensions=ext,crash=any(x in cmd(['dmesg']).lower() for x in ['segfault','general protection fault','kernel panic','invalid opcode']),uptime=float(pathlib.Path('/proc/uptime').read_text().split()[0]))
 try:d['renderer_fallback']='GALLIUM_OVERRIDE_CPU_CAPS=sse4.1' in pathlib.Path('/proc/'+d['shell_pid']+'/environ').read_bytes().decode().split(chr(0))
 except Exception:d['renderer_fallback']=False
 print('PEAROS_PROBE '+json.dumps(d),file=out)
 if d['crash'] and not reported:
  print('PEAROS_DMESG '+json.dumps(cmd(['dmesg'])),file=out)
  print('PEAROS_SHELL_JOURNAL '+json.dumps(cmd(['journalctl','-b','_COMM=gnome-shell','--no-pager','-o','short-monotonic'])),file=out);reported=True
 time.sleep(3)
'''

def connect_unix(path):
    # UNIX socket addresses have a short byte limit; workspace paths may be long.
    fd=os.open(path.parent,os.O_RDONLY|os.O_DIRECTORY)
    try:
        s=socket.socket(socket.AF_UNIX,socket.SOCK_STREAM)
        s.connect(f'/proc/self/fd/{fd}/{path.name}')
        return s
    finally:os.close(fd)

def prepare_copy(iso,out):
    from efi_boot import extract_efi_image
    copy=out/'test.iso';shutil.copyfile(iso,copy)
    efi=extract_efi_image(iso,out/'efi.img');conf=out/'refind-original.conf'
    subprocess.run(['mcopy','-i',str(efi),'::EFI/BOOT/refind.conf',str(conf)],check=True)
    match=re.search(r'^\s*options\s+"(.*)"\s*$',conf.read_text(),re.M)
    if not match:raise ValueError('No standard live boot entry')
    original=match.group(1).replace('""','"')
    if 'systemd.run=' in original:raise ValueError('Input already has a diagnostic boot command')
    payload=base64.b64encode(zlib.compress(GUEST_PROGRAM.encode(),9)).decode()
    command="/usr/bin/python3 -c 'import sys,zlib,base64;exec(zlib.decompress(base64.b64decode(sys.argv[1])))' "+payload
    options=original+' systemd.mask=serial-getty@ttyS0.service systemd.run="'+command+'" systemd.run_success_action=none systemd.run_failure_action=none'
    if len(options.encode())>2047:raise ValueError('Diagnostic kernel command line exceeds x86 limit')
    patched=out/'refind-test.conf'
    patched.write_text('timeout 1\nuse_nvram false\nresolution 1280 800\nscanfor manual\nmenuentry "PearOS acceptance test" {\n loader /EFI/VMLINUZ\n initrd /EFI/INITRD\n options "'+options.replace('"','""')+'"\n}\n')
    subprocess.run(['mcopy','-o','-i',str(efi),str(patched),'::EFI/BOOT/refind.conf'],check=True)
    # Extraction above has already validated the GPT bounds and ESP size.
    with iso.open('rb') as f:
        f.seek(512);h=f.read(92);table=struct.unpack_from('<Q',h,72)[0]*512;count,es=struct.unpack_from('<II',h,80)
        for i in range(count):
            f.seek(table+i*es);e=f.read(es)
            if e[:16]==uuid.UUID('c12a7328-f81f-11d2-ba4b-00a0c93ec93b').bytes_le:
                offset=struct.unpack_from('<Q',e,32)[0]*512;break
        else:raise ValueError('No ESP')
    with copy.open('r+b') as f:f.seek(offset);f.write(efi.read_bytes())
    return copy

def keep_awake(call,elapsed,last_input):
    # A real desktop may intentionally blank after five minutes without input.
    # Keep the test active without clicking, logging in or switching sessions.
    if elapsed-last_input<60:return last_input
    call('input-send-event',{'events':[{'type':'rel','data':{'axis':'x','value':1}}]})
    return elapsed

def observe(iso,out,seconds,accel):
    if not 120<=seconds<=600:raise ValueError('Observation must be 120–600 seconds')
    if out.exists():raise ValueError('Use a fresh evidence directory')
    out.mkdir(parents=True)
    evidence={'accepted':False,'input_iso':iso.name,'sha256':hashlib.file_digest(iso.open('rb'),'sha256').hexdigest()}
    probes=[];frames=[];process=None;serial=None;qmp=None;stream=None
    try:
        copy=prepare_copy(iso,out)
        code=Path('/usr/share/OVMF/OVMF_CODE_4M.fd');variables=Path('/usr/share/OVMF/OVMF_VARS_4M.fd')
        if not code.is_file() or not variables.is_file():raise ValueError('Matching OVMF 4M firmware is required')
        shutil.copy(variables,out/'vars.fd')
        mode=('kvm' if os.access('/dev/kvm',os.R_OK|os.W_OK) else 'tcg') if accel=='auto' else accel
        args=['qemu-system-x86_64','-machine','q35','-accel','kvm' if mode=='kvm' else 'tcg,thread=multi','-cpu','host' if mode=='kvm' else 'max','-m','4096','-smp','2','-drive','if=pflash,format=raw,unit=0,readonly=on,file='+str(code),'-drive','if=pflash,format=raw,unit=1,file='+str(out/'vars.fd'),'-boot','d','-cdrom',str(copy),'-display','none','-device','virtio-vga','-nic','none','-serial','unix:serial.sock,server=on,wait=off','-qmp','unix:qmp.sock,server=on,wait=off','-no-reboot']
        (out/'command.json').write_text(json.dumps(args,indent=2));evidence['accelerator']=mode;evidence['activity']='One-pixel relative pointer motion every 60 seconds to prevent inactivity blanking'
        with (out/'qemu.log').open('w') as log:process=subprocess.Popen(args,cwd=out,stdout=log,stderr=subprocess.STDOUT)
        started=time.monotonic()
        while not all((out/x).exists() for x in ['qmp.sock','serial.sock']):
            if process.poll() is not None or time.monotonic()-started>15:raise RuntimeError('QEMU did not start')
            time.sleep(.1)
        qmp=connect_unix(out/'qmp.sock');qmp.settimeout(15);stream=qmp.makefile('rwb',buffering=0);json.loads(stream.readline())
        def call(name,arguments=None):
            stream.write((json.dumps({'execute':name,**({'arguments':arguments} if arguments else {})})+'\n').encode())
            while True:
                r=json.loads(stream.readline())
                if 'error' in r:raise RuntimeError(r['error'])
                if 'return' in r:return r['return']
        call('qmp_capabilities');serial=connect_unix(out/'serial.sock');serial.setblocking(False)
        buffer=b'';next_frame=0;last_input=0
        with (out/'serial.log').open('wb') as raw:
            while time.monotonic()-started<seconds:
                elapsed=time.monotonic()-started
                if process.poll() is not None:raise RuntimeError('VM exited early')
                if select.select([serial],[],[],.1)[0]:
                    data=serial.recv(65536)
                    if not data:raise RuntimeError('Guest serial channel closed')
                    raw.write(data);raw.flush();buffer+=data
                    while b'\n' in buffer:
                        line,buffer=buffer.split(b'\n',1)
                        if b'PEAROS_PROBE ' not in line:continue
                        p=json.loads(line.split(b'PEAROS_PROBE ',1)[1].strip());p['host_seconds']=round(elapsed,2);probes.append(p)
                        print('Guest probe:',json.dumps({'seconds':round(elapsed),'healthy':assess_probe(p)['accepted'],'pid':p.get('shell_pid'),'foreground':p.get('foreground')}),flush=True)
                last_input=keep_awake(call,elapsed,last_input)
                if elapsed>=next_frame:
                    frame=out/f'frame-{int(elapsed):03}.ppm';call('screendump',{'filename':str(frame)})
                    from PIL import Image
                    png=frame.with_suffix('.png');Image.open(frame).save(png);frame.unlink()
                    m=frame_metrics(png);l=logo_metrics(png);frames.append({'file':png.name,'seconds':round(elapsed,2),**m,**l})
                    next_frame=elapsed+(1 if elapsed<120 else 5)
            evidence.update(assess_observation(probes,frames,seconds))
            call('quit');process.wait(timeout=15)
    except Exception as e:evidence['error']=str(e)
    finally:
        if process is not None and process.poll() is None:
            process.terminate()
            try:process.wait(timeout=10)
            except subprocess.TimeoutExpired:process.kill();process.wait()
        for s in [stream,qmp,serial]:
            if s is not None:s.close()
        for name in ['test.iso','efi.img','qmp.sock','serial.sock']:(out/name).unlink(missing_ok=True)
        (out/'guest-probes.json').write_text(json.dumps(probes,indent=2));(out/'frames.json').write_text(json.dumps(frames,indent=2));(out/'acceptance.json').write_text(json.dumps(evidence,indent=2))
    print(json.dumps(evidence,indent=2),flush=True)
    return evidence['accepted']

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--check-probe',type=Path);p.add_argument('--check-frame',type=Path)
    p.add_argument('--iso',type=Path);p.add_argument('--out',type=Path);p.add_argument('--seconds',type=int,default=360);p.add_argument('--accel',choices=['auto','kvm','tcg'],default='auto')
    a=p.parse_args()
    if a.check_probe:r=assess_probe(json.loads(a.check_probe.read_text()));print(json.dumps(r));raise SystemExit(0 if r['accepted'] else 1)
    if a.check_frame:r=frame_metrics(a.check_frame);print(json.dumps(r));raise SystemExit(0 if r['desktop_like'] else 1)
    if not a.iso or not a.out:p.error('--iso and --out are required')
    raise SystemExit(0 if observe(a.iso.resolve(),a.out.resolve(),a.seconds,a.accel) else 1)
