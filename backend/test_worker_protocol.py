"""Exercise the actual executable entry point, not just imported render modules."""
import json,os,subprocess,sys,tempfile,unittest
from pathlib import Path
class WorkerProtocolTests(unittest.TestCase):
    def test_production_entrypoint_and_preflight_rejection(self):
        with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as d:
            env={**os.environ,'MANARAH_DB':str(Path(d)/'worker.sqlite'),'PYTHONUTF8':'1'}
            def invoke(op,data):
                p=subprocess.run([sys.executable,str(Path(__file__).with_name('worker.py'))],input=json.dumps({'op':op,'data':data}),capture_output=True,encoding='utf-8',env=env,timeout=90)
                self.assertEqual(p.returncode,0,p.stderr)
                return json.loads(p.stdout)
            r=invoke('director_plan_idea',{'brief':'Smoke test','preset':'draft'})
            self.assertTrue(r['ok'],r)
            plan=r['value'];r=invoke('pipeline_preflight',{'plan':plan})
            self.assertTrue(r['ok'] and r['value']['ready'],r)
            plan['scenes'][0]['route']='character-2d'
            r=invoke('director_execute',{'plan':plan,'output':str(Path(d)/'not-created.mp4')})
            self.assertFalse(r['ok']);self.assertIn('Production preflight failed',r['error'])
            self.assertIn('Scene 1',r['error']);self.assertFalse((Path(d)/'not-created.mp4').exists())
