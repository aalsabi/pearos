import importlib.util
import json
from pathlib import Path
import shutil
import subprocess
import tempfile
import unittest
ROOT=Path(__file__).resolve().parents[1]

class IsoPreparationTests(unittest.TestCase):
    # Catches inherited hooks invoking appearance tools no longer installed.
    def test_prepare_removes_upstream_appearance_hooks(self):
        spec=importlib.util.spec_from_file_location('pearos_iso', ROOT/'scripts/iso.py')
        module=importlib.util.module_from_spec(spec); spec.loader.exec_module(module)
        with tempfile.TemporaryDirectory() as tmp:
            tmp=Path(tmp); upstream=tmp/'upstream'; upstream.mkdir()
            for folder in ['live-lists','hooks','data/refind/EFI/boot']: (upstream/folder).mkdir(parents=True)
            (upstream/'info.sh').write_text('name=#DISTNAME#\narch=#ARCH#\nnvidia=#IS_ISO_NVIDIA#\n')
            (upstream/'build.sh').write_text('# Generate Squashfs image\n')
            for hook in ['0-color-papirus.chroot','4-booster-setup.chroot','5-add-autologin.chroot']:
                (upstream/'hooks'/hook).write_text('exit 1\n')
            (upstream/'data/refind/EFI/boot/refind.conf').write_text('PikaOS')
            (upstream/'data/refind/refind_linux.conf').write_text('PikaOS')
            subprocess.run(['git','init','-q',str(upstream)],check=True)
            subprocess.run(['git','-C',str(upstream),'add','.'],check=True)
            subprocess.run(['git','-C',str(upstream),'-c','user.name=Fixture','-c','user.email=fixture@example.invalid','commit','-qm','fixture'],check=True)
            sha=subprocess.check_output(['git','-C',str(upstream),'rev-parse','HEAD'],text=True).strip()
            project=tmp/'project'; project.mkdir()
            (project/'VERSION').write_text('0.1.2\n')
            shutil.copytree(ROOT/'iso',project/'iso')
            (project/'upstream.lock.json').write_text(json.dumps({'pika_iso':{'commit':sha}}))
            module.ROOT=project
            out=module.prepare(tmp/'prepared',upstream)
            self.assertFalse((out/'hooks/0-color-papirus.chroot').exists())
            self.assertFalse((out/'hooks/4-booster-setup.chroot').exists())
            self.assertTrue((out/'hooks/90-pearos.chroot').is_file())
            self.assertEqual((out/'info.sh').read_text(),'name=PearOS\narch=amd64-v3\nnvidia=false\n')

if __name__=='__main__': unittest.main()
