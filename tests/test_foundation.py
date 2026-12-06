import hashlib
import os
from pathlib import Path
import subprocess
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]

def run(*args, **kw):
    return subprocess.run(args, text=True, capture_output=True, **kw)

class FoundationTests(unittest.TestCase):
    # Catches a build that emits metadata without the promised desktop payload.
    def test_packages_have_real_extractable_payloads(self):
        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp)
            p = run('python3', str(ROOT/'scripts/build.py'), '--out', str(out/'debs'))
            self.assertEqual(p.returncode, 0, p.stderr)
            files = sorted((out/'debs').glob('*.deb'))
            self.assertEqual(len(files), 6)
            for deb in files:
                name = run('dpkg-deb', '-f', str(deb), 'Package').stdout.strip()
                dest = out/name
                p = run('dpkg-deb', '-x', str(deb), str(dest))
                self.assertEqual(p.returncode, 0, p.stderr)
                if name == 'pearos-branding':
                    self.assertTrue((dest/'usr/share/backgrounds/pearos/tahoe-inspired.svg').is_file())
                    self.assertFalse((dest/'etc/os-release').exists())
                    theme=dest/'usr/share/plymouth/themes/pearos'
                    for asset in ['boot-logo.png','track.png','bar.png','shine.png']:
                        self.assertEqual((theme/asset).read_bytes()[:8],b'\x89PNG\r\n\x1a\n')
                elif name == 'pearos-settings':
                    self.assertTrue((dest/'usr/share/glib-2.0/schemas/99_pearos.gschema.override').is_file())
                    self.assertTrue((dest/'etc/dconf/db/local.d/90-pearos').is_file())
                elif name == 'pearos-orbit':
                    self.assertTrue((dest/'usr/bin/global-menu').is_file())
                    ext = dest/'usr/share/gnome-shell/extensions/global-menu@unmade.space'
                    self.assertGreater((ext/'extension.js').stat().st_size, 1000)
                    self.assertTrue((ext/'schemas/gschemas.compiled').is_file())
                    self.assertTrue((dest/'usr/lib/python3/dist-packages/globalmenu/run.py').is_file())
                elif name == 'pearos-archive-keyring':
                    key=dest/'usr/share/keyrings/pearos-archive-keyring.gpg'
                    self.assertEqual(key.read_bytes(),(ROOT/'keys/pearos-archive-keyring.gpg').read_bytes())
                    self.assertTrue((dest/'etc/apt/sources.list.d/pearos.sources').is_file())
                elif name == 'pearos-dock':
                    self.assertTrue((dest/'usr/share/gnome-shell/extensions/dash-to-dock@micxgx.gmail.com/stylesheet.css').is_file())
                else:
                    desc = run('dpkg-deb', '-f', str(deb), 'Description').stdout
                    self.assertIn('metapackage', desc)

    # Catches artifacts inheriting builder-specific writable permissions.
    def test_package_bytes_do_not_depend_on_builder_umask(self):
        with tempfile.TemporaryDirectory() as tmp:
            tmp=Path(tmp)
            for folder,mask in [('a',0o002),('b',0o022)]:
                p=run('python3',str(ROOT/'scripts/build.py'),'--out',str(tmp/folder),preexec_fn=lambda mask=mask: os.umask(mask))
                self.assertEqual(p.returncode,0,p.stderr)
            left={p.name:hashlib.sha256(p.read_bytes()).hexdigest() for p in (tmp/'a').glob('*.deb')}
            right={p.name:hashlib.sha256(p.read_bytes()).hexdigest() for p in (tmp/'b').glob('*.deb')}
            self.assertEqual(left,right)

    # Catches mutable or corrupt upstream inputs being silently accepted.
    def test_artcraft_download_rejects_bad_digest(self):
        with tempfile.TemporaryDirectory() as tmp:
            import json
            tmp = Path(tmp)
            source = tmp/'source.flatpak'
            source.write_bytes(b'not-a-valid-pinned-download')
            lock = tmp/'lock.json'
            lock.write_text(json.dumps({'artcraft':[{'name':'wordcraft','url':source.as_uri(), 'sha256':'0'*64}]}))
            p = run('python3', str(ROOT/'scripts/fetch-artcraft.py'), '--lock', str(lock), '--out', str(tmp/'out'))
            self.assertNotEqual(p.returncode, 0)
            self.assertIn('SHA256 mismatch', p.stderr)
            self.assertFalse((tmp/'out/wordcraft.flatpak').exists())

    def test_guest_journal_requires_diagnostic_mode(self):
        with tempfile.TemporaryDirectory() as tmp:
            p=run('python3',str(ROOT/'scripts/capture-boot.py'),'--iso',str(ROOT/'README.md'),'--out',tmp,'--guest-journal')
            self.assertNotEqual(p.returncode,0)
            self.assertIn('requires --diagnostic-kernel',p.stderr)

    # Catches accidentally running a privileged image mutation on this machine.
    def test_iso_build_refuses_local_host(self):
        env = dict(os.environ)
        env.pop('GITHUB_ACTIONS', None)
        p = run('python3', str(ROOT/'scripts/iso.py'), '--build', env=env)
        self.assertNotEqual(p.returncode, 0)
        self.assertIn('disposable GitHub Actions', p.stderr)

if __name__ == '__main__':
    unittest.main()
