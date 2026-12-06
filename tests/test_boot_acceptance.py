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

    def test_observer_waits_for_shell_readiness_before_extension_queries(self):
        import importlib.util, io, types, json
        from unittest.mock import patch
        spec=importlib.util.spec_from_file_location('observer',ROOT/'scripts/boot_acceptance.py')
        m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m)
        for state,crash,bad in [('activating',False,False),('active',False,False),('active',True,False),('active',False,True)]:
            calls=[]
            def check(a,**kw):
                calls.append(a)
                if a[:2]==['loginctl','list-sessions']:return '1 1001 pikaos'
                if a[:2]==['loginctl','show-session']:return 'Type=wayland\nActive=yes\nVTNr=2'
                if 'org.gnome.Shell@user.service' in a:return state
                if 'busctl' in a:return json.dumps({'type':'a{sa{sv}}','data':[{e:{'state':{'type':'d','data':3 if bad and e=='desktop@pearos.local' else 1}} for e in m.EXTENSIONS}]})
                if a[0]=='pgrep':return '123'
                if a[0]=='dmesg':return 'gnome-shell: segfault at 0' if crash else ''
                return 'active'
            def stop(_):raise StopIteration
            class GuestPath:
                def __init__(self,p):self.p=p
                def read_text(self):return 'tty2' if 'tty0' in self.p else '120 0'
            modules={'subprocess':types.SimpleNamespace(check_output=check,run=lambda *a,**kw:None,DEVNULL=-3),
                     'pwd':types.SimpleNamespace(getpwnam=lambda _:types.SimpleNamespace(pw_uid=1001)),
                     'time':types.SimpleNamespace(sleep=stop,monotonic=lambda:120),
                     'pathlib':types.SimpleNamespace(Path=GuestPath)}
            output=io.StringIO()
            with patch.dict('sys.modules',modules),patch('builtins.open',return_value=output):
                with self.assertRaises(StopIteration):exec(m.GUEST_PROGRAM,{})
            queries=[a for a in calls if 'busctl' in a]
            self.assertEqual(len(queries),1 if state=='active' else 0,
                             'Starting extension clients before Shell readiness adds work to slow first login')

            if queries:
                self.assertIn('--auto-start=no',queries[0])
                self.assertEqual(queries[0][-4:],['org.gnome.Shell','/org/gnome/Shell','org.gnome.Shell.Extensions','ListExtensions'])
            probe=json.loads(next(l.split(' ',1)[1] for l in output.getvalue().splitlines() if l.startswith('PEAROS_PROBE ')))
            self.assertEqual(set(probe['extensions']),m.EXTENSIONS-{'desktop@pearos.local'} if bad else m.EXTENSIONS if state=='active' else set())

            if crash:
                self.assertIn('PEAROS_DMESG ',output.getvalue(),'Kernel fault location must survive session shutdown')
                self.assertIn('PEAROS_SHELL_JOURNAL ',output.getvalue(),'Retain the Shell journal rather than only the noisy final user teardown')

    def test_keep_awake_uses_only_small_bounded_pointer_motion(self):
        import importlib.util
        spec=importlib.util.spec_from_file_location('activity',ROOT/'scripts/boot_acceptance.py')
        m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m)
        calls=[]
        def call(*args):calls.append(args)
        self.assertTrue(hasattr(m,'keep_awake'),'Prevent inactivity blanking without changing guest policy or activating a hidden user')
        last=m.keep_awake(call,59,0);self.assertEqual(calls,[])
        last=m.keep_awake(call,60,last);self.assertEqual(last,60)
        m.keep_awake(call,61,last);self.assertEqual(len(calls),1)
        m.keep_awake(call,120,last);self.assertEqual(len(calls),2)
        for command,args in calls:
            self.assertEqual(command,'input-send-event')
            self.assertEqual(args,{'events':[{'type':'rel','data':{'axis':'x','value':1}}]})
