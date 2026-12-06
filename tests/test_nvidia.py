import copy
import importlib.util
import json
import os
from pathlib import Path
import shutil
import subprocess
import tempfile
import unittest
ROOT=Path(__file__).resolve().parents[1]

def load(name,path):
    spec=importlib.util.spec_from_file_location(name,path)
    module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module);return module

class NvidiaTests(unittest.TestCase):
    def test_nvidia_variant_prepares_closed_580_and_distinct_boot_identity(self):
        module=load('iso_nvidia',ROOT/'scripts/iso.py')
        import inspect
        self.assertIn('variant',inspect.signature(module.prepare).parameters,'Missing explicit NVIDIA build variant')
        with tempfile.TemporaryDirectory() as tmp:
            t=Path(tmp);u=t/'upstream';u.mkdir()
            for d in ['hooks','live-lists','chroot_scripts','data/refind/EFI/boot','nvidia-enablement/hooks','nvidia-enablement/data/refind/EFI/boot']:(u/d).mkdir(parents=True,exist_ok=True)
            (u/'info.sh').write_text('export ISO_DISTNAME="#DISTNAME#"\nexport ISO_ARCH="#ARCH#"\nexport ISO_NVIDIA=#IS_ISO_NVIDIA#\nexport ISO_RELEASE="4.0"\n')
            (u/'build.sh').write_text('# Generate Squashfs image\n')
            (u/'chroot_scripts/0-chroot.sh').write_text('apt-get install kernel-pika  --yes\n')
            for h in ['0-color-papirus.chroot','4-booster-setup.chroot','5-add-autologin.chroot']:(u/'hooks'/h).write_text('exit 1\n')
            for name in ['data/refind/EFI/boot/refind.conf','data/refind/refind_linux.conf']:
                (u/name).write_text('PikaOS standard')
                (u/'nvidia-enablement'/name).write_text('PikaOS modules_load=nvidia nvidia-drm.modeset=1')
            (u/'nvidia-enablement/hooks/3-install-nvidia-driver.chroot').write_text('apt-get install pika-nvidia-open-driver2\n')
            subprocess.run(['git','init','-q',str(u)],check=True);subprocess.run(['git','-C',str(u),'add','.'],check=True)
            subprocess.run(['git','-C',str(u),'-c','user.name=Fixture','-c','user.email=fixture@example.invalid','commit','-qm','fixture'],check=True)
            sha=subprocess.check_output(['git','-C',str(u),'rev-parse','HEAD'],text=True).strip()
            project=t/'project';project.mkdir();(project/'VERSION').write_text('0.1.4\n');shutil.copytree(ROOT/'iso',project/'iso')
            (project/'upstream.lock.json').write_text(json.dumps({'pika_iso':{'commit':sha}}));module.ROOT=project
            out=module.prepare(t/'prepared',u,variant='nvidia-mx250')
            info=subprocess.check_output(['bash','-c','source "$1"; printf "%s\\n" "$ISO_DISTNAME" "$ISO_NVIDIA" "$ISO_RELEASE"','fixture',str(out/'info.sh')],text=True)
            self.assertEqual(info.splitlines(),['PearOS-NVIDIA-580','true','0.1.4'])
            profile=json.loads((out/'graphics-profile.json').read_text());self.assertEqual(profile['kernel_release'],'6.18.55-pikaos')
            stub=t/'bin';stub.mkdir();capture=t/'args'
            (stub/'apt-get').write_text('#!/bin/sh\nprintf "%s\\n" "$@" > "$CAPTURE"\n');(stub/'apt-get').chmod(0o755)
            subprocess.run(['bash',str(out/'hooks/3-install-nvidia-driver.chroot')],check=True,env={**os.environ,'PATH':str(stub)+':'+os.environ['PATH'],'CAPTURE':str(capture)})
            args=capture.read_text().splitlines()
            self.assertIn('nvidia-driver-580=580.196.07-101pika2',args)
            self.assertIn('kernel-pika-legacy=7.3.5-101pika1',args)
            self.assertFalse(any('open-driver' in x for x in args))
            self.assertIn('nvidia-drm.modeset=1',(out/'data/refind/EFI/boot/refind.conf').read_text())
            with self.assertRaises(ValueError):module.prepare(t/'bad',u,variant='typo')

    def test_initrd_inventory_accepts_actual_hyphenated_and_compressed_modules(self):
        path=ROOT/'scripts/verify-nvidia.py';self.assertTrue(path.is_file())
        m=load('nvidia_inventory',path)
        self.assertTrue(hasattr(m,'initrd_modules'),'Missing actual initrd filename normalization')
        listing='usr/lib/modules/nvidia.ko\nusr/lib/modules/nvidia-modeset.ko.zst\nusr/lib/modules/nvidia-uvm.ko.xz\nusr/lib/modules/nvidia_drm.ko\nusr/lib/modules/nvidia.ko.bak\n'
        self.assertEqual(m.initrd_modules(listing),['nvidia','nvidia_drm','nvidia_modeset','nvidia_uvm'])

    def test_preflight_rejects_wrong_driver_kernel_missing_modules_and_userspace(self):
        path=ROOT/'scripts/verify-nvidia.py';self.assertTrue(path.is_file(),'Missing actual NVIDIA payload verifier')
        m=load('nvidia_verify',path)
        profile={'kernel_release':'6.18.55-pikaos','driver_version':'580.196.07','packages':{'nvidia-driver-580':'580.196.07-101pika2'}}
        report={'kernel':'6.18.55-pikaos','kernels':['6.18.55-pikaos'],'packages':dict(profile['packages']),
                'modules':{n:{'version':'580.196.07','license':'NVIDIA','vermagic':'6.18.55-pikaos SMP preempt mod_unload','filename':'/usr/lib/modules/6.18.55-pikaos/'+n+'.ko'} for n in ['nvidia','nvidia_modeset','nvidia_uvm','nvidia_drm']},
                'initrd_modules':['nvidia','nvidia_modeset','nvidia_uvm','nvidia_drm'],'egl_glx':True,'smi_elf':True,'nouveau_blacklisted':True}
        m.validate(report,profile)
        for key,value in [('kernel','7.3.5-pikaos'),('initrd_modules',['nvidia']),('egl_glx',False),('smi_elf',False),('nouveau_blacklisted',False),('kernels',['6.18.55-pikaos','7.3.5-pikaos'])]:
            bad=copy.deepcopy(report);bad[key]=value
            with self.subTest(key=key),self.assertRaises(ValueError):m.validate(bad,profile)
        for key,value in [('version','620.73.04'),('license','Dual MIT/GPL'),('vermagic','7.3.5-pikaos SMP')]:
            bad=copy.deepcopy(report);bad['modules']['nvidia'][key]=value
            with self.subTest(key=key),self.assertRaises(ValueError):m.validate(bad,profile)
        bad=copy.deepcopy(report);del bad['modules']['nvidia_drm']
        with self.assertRaises(ValueError):m.validate(bad,profile)
        bad=copy.deepcopy(report);bad['packages']['nvidia-driver-580']='620.73.04'
        with self.assertRaises(ValueError):m.validate(bad,profile)
