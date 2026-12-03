import json,sys,tempfile,unittest,subprocess,os,time,shutil
from unittest.mock import patch
from pathlib import Path
from unittest.mock import Mock
from studio_mcp_server import Studio

class StudioMCPTests(unittest.TestCase):
    def test_plan_and_approval(self):
        def execute(op,d):
            if op=='director_blueprint':return {'scenes':[{'duration':5,'route':'auto'}]}
            if op=='pipeline_preflight':return {'ready':True}
            raise AssertionError(op)
        with tempfile.TemporaryDirectory() as root:
            s=Studio(execute,root)
            p=s.call('plan_video',{'title':'Demo','preset':'draft','scenes':[{'title':'Hello','seconds':5}]})
            self.assertTrue(p['preflight']['ready'])
            with self.assertRaises(ValueError):s.call('plan_video',{'title':'Demo','preset':'draft','target_seconds':6,'scenes':[{'title':'Hello','seconds':5}]})
            s.allow_paid=False
            with self.assertRaises(PermissionError):s.call('plan_video',{'title':'Demo','preset':'draft','voice_id':'voice1','scenes':[{'title':'Hello','seconds':5}]})
            s.allow_paid=True
            paid=s.call('plan_video',{'title':'Demo','preset':'draft','voice_id':'voice1','scenes':[{'title':'Hello','seconds':5}]})
            with self.assertRaises(PermissionError):s.call('start_render',{'plan_id':paid['plan_id'],'approved':True})
            self.assertEqual(p['scenes'][0]['route'],'original-motion')
            with self.assertRaises(PermissionError):s.call('start_render',{'plan_id':p['plan_id'],'approved':False})
            with self.assertRaises(ValueError):s.call('analyze_reference',{'filename':'../private.mp4'})
            with self.assertRaises(ValueError):s.call('plan_video',{'title':'Demo','preset':'draft','scenes':[{'title':'Hello','seconds':5,'path':'secret'}]})
    def test_wire_protocol(self):
        with tempfile.TemporaryDirectory() as root:
            import os
            env={**os.environ,'MANARAH_MCP_ROOT':root,'PYTHONUTF8':'1'}
            requests=[{'jsonrpc':'2.0','id':1,'method':'initialize','params':{'protocolVersion':'2025-06-18'}},{'jsonrpc':'2.0','method':'notifications/initialized'},{'jsonrpc':'2.0','id':2,'method':'tools/list'}]
            p=subprocess.run([sys.executable,str(Path(__file__).with_name('worker.py')),'--mcp'],input='\n'.join(json.dumps(x) for x in requests)+'\n',capture_output=True,text=True,encoding='utf-8',env=env,timeout=60)
            self.assertEqual(p.returncode,0,p.stderr)
            rows=[json.loads(l) for l in p.stdout.splitlines()]
            self.assertEqual(len(rows),2)
            self.assertEqual(rows[0]['result']['protocolVersion'],'2025-06-18')
            self.assertIn('start_render',[t['name'] for t in rows[1]['result']['tools']])
    @unittest.skipUnless(shutil.which('ffmpeg') and shutil.which('ffprobe'),'FFmpeg required')
    def test_real_local_render(self):
        from worker import execute
        with tempfile.TemporaryDirectory() as root:
            with patch.dict(os.environ,{'MANARAH_DB':str(Path(root)/'projects.sqlite'),'MANARAH_MCP_ALLOW_PAID':'0'}):
                s=Studio(execute,Path(root)/'output')
                plan=s.call('plan_video',{'title':'MCP demo','preset':'draft','scenes':[{'title':'Original motion','seconds':3,'narration':'A local test.'}]})
                self.assertTrue(plan['preflight']['ready'],plan)
                job=s.call('start_render',{'plan_id':plan['plan_id'],'approved':True})
                deadline=time.monotonic()+120
                while time.monotonic()<deadline:
                    status=s.call('render_status',{'job_id':job['job_id']})
                    if status['state']!='running':break
                    time.sleep(.25)
                self.assertEqual(status['state'],'completed',status)
                self.assertTrue(Path(status['output']).is_file())
                self.assertTrue(Path(status['project']).is_file())
                self.assertTrue(status['review']['decoded'])
                self.assertAlmostEqual(status['duration'],3,delta=.2)
                self.assertTrue(status['studioProjectName'])
                saved=execute('project_load',{'name':status['studioProjectName']})
                self.assertTrue(saved['clips'])
                self.assertTrue(status['durationMatches'])
                source=s.inputs/'source.mp4';shutil.copyfile(status['output'],source)
                imported=s.call('import_video',{'filename':'source.mp4','therapy':False})
                edit=s.call('plan_edit',{'source_id':imported['source_id'],'commands':[{'op':'grade','style':'cinematic'},{'op':'remove_range','start':0,'end':1}], 'approve_cuts':True,'target_seconds':2})
                self.assertTrue(edit['preflight']['ready'],edit)
                job=s.call('start_render',{'plan_id':edit['plan_id'],'approved':True})
                deadline=time.monotonic()+120
                while time.monotonic()<deadline:
                    edited=s.call('render_status',{'job_id':job['job_id']})
                    if edited['state']!='running':break
                    time.sleep(.25)
                self.assertEqual(edited['state'],'completed',edited)
                self.assertTrue(edited['durationMatches'],edited)
                self.assertTrue(source.is_file())

if __name__=='__main__':unittest.main()

