import json
from pathlib import Path
import subprocess
import tempfile
import unittest

ROOT=Path(__file__).resolve().parents[1]
EXT=['desktop@pearos.local','global-menu@unmade.space','dash-to-dock@micxgx.gmail.com']

class BootAcceptanceTests(unittest.TestCase):
    def check_probe(self,probe):
        with tempfile.TemporaryDirectory() as tmp:
            p=Path(tmp)/'probe.json';p.write_text(json.dumps(probe))
            return subprocess.run(['python3',str(ROOT/'scripts/boot_acceptance.py'),'--check-probe',str(p)],capture_output=True,text=True)

    def test_active_wayland_user_with_all_extensions_is_eligible(self):
        result=self.check_probe(dict(active=True,foreground=True,type='wayland',gdm=True,shell_pid='123',extensions=EXT,crash=False))
        self.assertEqual(result.returncode,0,result.stderr)
        self.assertTrue(json.loads(result.stdout)['accepted'])

    def test_running_shell_behind_greeter_or_crash_cannot_pass(self):
        base=dict(active=True,foreground=True,type='wayland',gdm=True,shell_pid='123',extensions=EXT,crash=False)
        for changes in [dict(active=False),dict(foreground=False),dict(crash=True),dict(extensions=EXT[:2]),dict(type='x11'),dict(shell_pid='')]:
            result=self.check_probe({**base,**changes})
            self.assertEqual(result.returncode,1,result.stderr)
            self.assertFalse(json.loads(result.stdout)['accepted'])

    def test_black_frame_is_rejected_separately_from_guest_state(self):
        with tempfile.TemporaryDirectory() as tmp:
            p=Path(tmp)/'black.ppm';p.write_bytes(b'P6\n64 40\n255\n'+b'\0'*(64*40*3))
            result=subprocess.run(['python3',str(ROOT/'scripts/boot_acceptance.py'),'--check-frame',str(p)],capture_output=True,text=True)
            self.assertEqual(result.returncode,1,result.stderr)
            self.assertFalse(json.loads(result.stdout)['desktop_like'])

    def test_observation_requires_fresh_stable_user_motion_and_final_desktop(self):
        import importlib.util
        spec=importlib.util.spec_from_file_location('boot_acceptance',ROOT/'scripts/boot_acceptance.py')
        m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m)
        self.assertTrue(hasattr(m,'assess_observation'),'Missing complete observation gate')
        healthy=dict(active=True,foreground=True,type='wayland',gdm=True,shell_pid='123',extensions=EXT,crash=False)
        probes=[dict(healthy,host_seconds=t) for t in [0,15,30,45,60]]
        frames=[dict(logo=True,geometry='1280x800',bar_span=4,bar_hash='a',desktop_like=False),dict(logo=True,geometry='1280x800',bar_span=20,bar_hash='b',desktop_like=False),dict(logo=False,desktop_like=True)]
        self.assertTrue(m.assess_observation(probes,frames,60)['accepted'])
        self.assertFalse(m.assess_observation(probes,frames,90)['accepted'],'stale probes must fail')
        self.assertFalse(m.assess_observation(probes[:-1]+[dict(probes[-1],shell_pid='999')],frames,60)['accepted'],'restarted Shell must fail stability')
        self.assertFalse(m.assess_observation(probes,frames[:-1]+[dict(logo=False,desktop_like=False)],60)['accepted'],'final black display must fail')
        self.assertFalse(m.assess_observation(probes,frames[:1]+frames[-1:],60)['accepted'],'static splash must fail')
        self.assertFalse(m.assess_observation([dict(p,crash=True) if i==1 else p for i,p in enumerate(probes)],frames,60)['accepted'],'any guest crash must fail')
