#!/usr/bin/env python3
"""Download locked upstream Flatpak bundles; never install or execute them."""
import argparse
import hashlib
import json
from pathlib import Path
import urllib.request

ROOT=Path(__file__).resolve().parents[1]

def fetch(lock, out):
    out.mkdir(parents=True,exist_ok=True)
    for app in json.loads(lock.read_text())['artcraft']:
        name=app['name']
        if name not in {'wordcraft','gridcraft','deckcraft','pdfcraft'}:
            raise SystemExit('Unexpected ARTCRAFT component')
        dest=out/(name+'.flatpak')
        if dest.exists() and hashlib.sha256(dest.read_bytes()).hexdigest()==app['sha256']:
            print(name+': verified cached bundle')
            continue
        partial=dest.with_suffix('.part')
        try:
            with urllib.request.urlopen(app['url'],timeout=120) as response, partial.open('wb') as f:
                while chunk:=response.read(1024*1024):
                    f.write(chunk)
            if hashlib.sha256(partial.read_bytes()).hexdigest()!=app['sha256']:
                raise SystemExit('SHA256 mismatch: '+name)
            partial.replace(dest)
            print(name+': verified '+app['sha256'],flush=True)
        finally:
            partial.unlink(missing_ok=True)

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--lock',type=Path,default=ROOT/'upstream.lock.json')
    p.add_argument('--out',type=Path,default=ROOT/'.cache/artcraft')
    a=p.parse_args(); fetch(a.lock,a.out)
