import os
from pathlib import Path
import subprocess
import tempfile
import unittest
ROOT=Path(__file__).resolve().parents[1]

def call(*a,**kw):
    return subprocess.run(a,capture_output=True,text=True,**kw)

class RepositoryTests(unittest.TestCase):
    # Catches broken Release hashes/signatures/paths that a file listing misses.
    def test_signed_repository_can_update_and_download_in_isolated_apt(self):
        with tempfile.TemporaryDirectory() as tmp:
            tmp=Path(tmp); tmp.chmod(0o755)
            home=tmp/'gpg'; home.mkdir(mode=0o700)
            env={**os.environ,'GNUPGHOME':str(home)}
            p=call('gpg','--batch','--passphrase','','--quick-generate-key','PearOS CI test <test@example.invalid>','ed25519','sign','1d',env=env)
            self.assertEqual(p.returncode,0,p.stderr)
            key=call('gpg','--with-colons','--list-keys',env=env).stdout.split('fpr:::::::::')[1].split(':')[0]
            p=call('python3',str(ROOT/'scripts/repository.py'),'--debs',str(ROOT/'dist/debs'),'--out',str(tmp/'repo'),'--key',key,env=env)
            self.assertEqual(p.returncode,0,p.stderr)
            p=call('gpgv','--keyring',str(tmp/'repo/pearos-archive-keyring.gpg'),str(tmp/'repo/dists/pearos/InRelease'))
            self.assertEqual(p.returncode,0,p.stderr)
            apt=tmp/'apt'; (apt/'lists/partial').mkdir(parents=True); (apt/'archives/partial').mkdir(parents=True)
            empty=apt/'empty'; empty.mkdir()
            config=apt/'apt.conf'
            config.write_text(f'Dir::Etc::main "/dev/null"; Dir::Etc::parts "{empty}"; APT::Update::Error-Mode "any";\n')
            aptenv={**os.environ,'APT_CONFIG':str(config)}
            source=apt/'sources.list'
            source.write_text(f'deb [signed-by={tmp}/repo/pearos-archive-keyring.gpg] file:{tmp}/repo pearos main\n')
            opts=['-o','Dir::Etc::sourcelist='+str(source),'-o','Dir::Etc::sourceparts='+str(empty),'-o','Dir::Etc::main=-','-o','Dir::Etc::parts=-','-o','Dir::State::lists='+str(apt/'lists'),'-o','Dir::Cache::archives='+str(apt/'archives'),'-o','Dir::State::status=/dev/null','-o','Debug::NoLocking=1','-o','APT::Get::List-Cleanup=0','-o','APT::Sandbox::User='+__import__('getpass').getuser()]
            p=call('apt-get',*opts,'update',env=aptenv)
            self.assertEqual(p.returncode,0,p.stdout+p.stderr)
            p=call('apt-get',*opts,'download','pearos-branding',cwd=apt,env=aptenv)
            self.assertEqual(p.returncode,0,p.stdout+p.stderr)
            self.assertTrue(list(apt.glob('pearos-branding*.deb')))
            # Tampering must be refused by APT, not just by our own hash checker.
            release=tmp/'repo/dists/pearos/InRelease'
            release.write_text(release.read_text().replace('Origin: PearOS','Origin: Forged'))
            p=call('apt-get',*opts,'update',env=aptenv)
            self.assertNotEqual(p.returncode,0,p.stdout+p.stderr)

if __name__=='__main__': unittest.main()
