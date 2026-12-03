import tempfile,os,unittest
from pathlib import Path
from unittest.mock import patch
from creative_execution import prepare,connection_doctor
from motion_compiler import starter
from executive_director import plan_idea,execute
class ExecutionTests(unittest.TestCase):
    def test_budget_reuse_and_real_export(self):
        with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as d,patch.dict(os.environ,{'MANARAH_DB':str(Path(d)/'db.sqlite')}):
            p=plan_idea('First lesson','draft')
            p['scenes'][0].update(route='original-motion',duration=3)
            opts={'approved':True,'maxCalls':1}
            with patch('creative_execution.prepare',side_effect=lambda p,o,progress:prepare(p,o,progress,designer=lambda brief,preset,seconds,provider:starter('Original designed lesson',['First'],preset,seconds))):
                r=execute(p,Path(d)/'result.mp4',execution_options=opts)
            self.assertEqual(r['designExecution']['calls'],1)
            self.assertTrue(r['review']['decoded'])
            self.assertEqual(r['project']['clips'][0]['engineMetadata']['editableProps']['scene']['name'],'Original designed lesson')
            again,report=prepare(p,opts,designer=lambda *a:self.fail('Should reuse cached design'))
            self.assertEqual(report['reused'],1)
            self.assertEqual(report['calls'],0)
            self.assertNotIn('originalScene',p['scenes'][0])
    def test_consent_and_budget(self):
        p=plan_idea('First\nSecond','draft')
        for s in p['scenes']:s['route']='original-motion'
        with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as d,patch.dict(os.environ,{'MANARAH_DB':str(Path(d)/'db.sqlite')}):
            with self.assertRaises(PermissionError):prepare(p,{'maxCalls':1})
            with self.assertRaises(ValueError):prepare(p,{'approved':True,'maxCalls':1},designer=lambda *a:self.fail('Budget must be checked first'))
            with self.assertRaises(PermissionError):prepare({**p,'therapy':True},{'approved':True})
    def test_doctor(self):
        with self.assertRaises(PermissionError):connection_doctor('codex')
        with patch('creative_execution.provider_capabilities',return_value={'providers':{'codex':{'installed':True}}}):
            self.assertTrue(connection_doctor('codex',True,ask=lambda *a,**k:{'manarah':'ok'})['ready'])
    def test_resume_final_only(self):
        from production_journal import finalize_checkpoint,recover
        with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as d,patch.dict(os.environ,{'MANARAH_DB':str(Path(d)/'db.sqlite')}):
            p=plan_idea('First','draft');p['scenes'][0].update(route='original-motion',duration=3)
            with patch('executive_director.self_improve_quality_loop',side_effect=RuntimeError('simulated final render failure')):
                with self.assertRaises(RuntimeError):execute(p,Path(d)/'failed.mp4')
            from production_journal import list_runs
            runs=list_runs();run=runs[0]
            saved=recover(run['runId'])['project']
            with self.assertRaises(ValueError):finalize_checkpoint(run['runId'],{**saved,'title':'changed'},Path(d)/'invalid.mp4')
            result=finalize_checkpoint(run['runId'],saved,Path(d)/'resumed.mp4')
            self.assertTrue(result['review']['decoded'])
            self.assertTrue(result['resumedLocalRender'])
            self.assertEqual(result['taskGraph']['status'],'completed')
