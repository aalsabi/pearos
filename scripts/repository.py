#!/usr/bin/env python3
"""Create a signed APT repository. Requires an existing secret signing key."""
import argparse
from datetime import datetime,timedelta,timezone
import gzip
from pathlib import Path
import shutil
import subprocess

def run(*a,**kw):
    return subprocess.run(a,check=True,**kw)

def publish(debs,out,key):
    debs=debs.resolve(); out=out.resolve()
    files=sorted(debs.glob('*.deb'))
    if not files: raise SystemExit('No .deb payloads to publish')
    if out.exists(): raise SystemExit('Output already exists; use a fresh staging directory')
    # Verify the key is usable before creating any publication output.
    run('gpg','--batch','--list-secret-keys',key,stdout=subprocess.DEVNULL)
    out.mkdir(parents=True)
    pool=out/'pool/main'; pool.mkdir(parents=True)
    for deb in files: shutil.copy(deb,pool/deb.name)
    # Always offer corresponding source beside Orbit/Dock binary packages.
    source=Path(__file__).resolve().parents[1]/'dist/pearos-source.tar.gz'
    if not source.is_file(): raise SystemExit('Build dist/pearos-source.tar.gz before publishing')
    shutil.copy(source,out/source.name)
    binary=out/'dists/pearos/main/binary-amd64'; binary.mkdir(parents=True)
    index=run('apt-ftparchive','packages','pool',cwd=out,capture_output=True).stdout
    (binary/'Packages').write_bytes(index)
    (binary/'Packages.gz').write_bytes(gzip.compress(index,mtime=0))
    release=out/'dists/pearos/Release'
    generated=run('apt-ftparchive','release','dists/pearos',cwd=out,capture_output=True).stdout
    until=(datetime.now(timezone.utc)+timedelta(days=30)).strftime('%a, %d %b %Y %H:%M:%S +0000')
    release.write_bytes(('Origin: PearOS\nLabel: PearOS Foundation\nSuite: pearos\nCodename: pearos\nArchitectures: amd64\nComponents: main\nDescription: PearOS experimental native overlay\nValid-Until: '+until+'\n').encode()+generated)
    common=['gpg','--batch','--yes','--local-user',key]
    run(*common,'--clearsign','--output',str(release.with_name('InRelease')),str(release))
    run(*common,'--armor','--detach-sign','--output',str(release.with_name('Release.gpg')),str(release))
    pub=run('gpg','--batch','--export',key,capture_output=True).stdout
    (out/'pearos-archive-keyring.gpg').write_bytes(pub)
    fingerprint=run('gpg','--batch','--with-colons','--fingerprint',key,capture_output=True,text=True).stdout
    (out/'FINGERPRINT.txt').write_text('\n'.join(line.split(':')[9] for line in fingerprint.splitlines() if line.startswith('fpr:'))+'\n')
    run('gpgv','--keyring',str(out/'pearos-archive-keyring.gpg'),str(release.with_name('InRelease')))
    (out/'index.html').write_text('<!doctype html><title>PearOS experimental APT overlay</title><h1>PearOS Foundation</h1><p>Experimental packages; no boot-tested installer release yet.</p><p><a href="pearos-archive-keyring.gpg">APT key</a> · <a href="FINGERPRINT.txt">Fingerprint</a> · <a href="pearos-source.tar.gz">Corresponding source</a></p>')
    (out/'.nojekyll').touch()

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--debs',type=Path,required=True); p.add_argument('--out',type=Path,required=True); p.add_argument('--key',required=True)
    a=p.parse_args(); publish(a.debs,a.out,a.key)
