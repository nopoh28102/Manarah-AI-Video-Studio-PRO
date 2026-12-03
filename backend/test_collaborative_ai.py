import unittest
from collaborative_ai import solve
from orchestrator import invoke_provider,provider_capabilities
class CollaborationTests(unittest.TestCase):
    def test_three_provider_handoffs(self):
        calls=[]
        def ask(provider,prompt,**kw):
            calls.append((provider,prompt,kw))
            return {'commands':[{'op':'grade','style':'warm'}]} if provider=='codex' else {'notes':provider+' handoff'}
        result=solve('Return commands JSON',ask)
        self.assertEqual([x[0] for x in calls],['claude','antigravity','codex'])
        self.assertIn('claude handoff',calls[1][1]);self.assertIn('antigravity handoff',calls[2][1])
        self.assertTrue(all(x[2]['retries']==0 for x in calls))
        self.assertEqual(result['commands'][0]['style'],'warm')
    def test_failure_stops_without_fallback(self):
        calls=[]
        def ask(p,*a,**kw):
            calls.append(p)
            raise RuntimeError('quota')
        with self.assertRaises(RuntimeError):solve('task',ask)
        self.assertEqual(calls,['claude'])
    def test_no_local_model_or_cloud_in_privacy_mode(self):
        with self.assertRaises(ValueError):invoke_provider('ollama','test')
        with self.assertRaises(PermissionError):invoke_provider('collaborative','test',local_only=True)
        self.assertNotIn('ollama',provider_capabilities()['providers'])

    def test_three_agents_to_actual_director_export(self):
        import os,tempfile
        from pathlib import Path
        from unittest.mock import patch
        from orchestrator import run_12_agent_studio,AGENT_ROLES_12
        from executive_director import plan_idea,execute
        providers=[]
        def fake(provider,prompt,model='',**kw):
            n=len(providers);providers.append(provider)
            result={'decisions':[{'role':r[0],'notes':'reviewed '+r[0]} for r in AGENT_ROLES_12[n*4:(n+1)*4]]}
            if n==2:result['blueprint']={'title':'A visual lesson','scenes':[{'title':'A visual lesson','narration':'A visual lesson','items':['First','Second'],'seconds':3,'route':'original-motion','sfxPrompt':'soft paper turn'}]}
            return result
        def studio(brief,provider,**kw):return run_12_agent_studio(brief,provider,ask=fake,**kw)
        with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as d,patch.dict(os.environ,{'MANARAH_DB':str(Path(d)/'db.sqlite')}),patch('executive_director.run_12_agent_studio',side_effect=studio):
            plan=plan_idea('A visual lesson','draft','collaborative')
            self.assertEqual(providers,['claude','antigravity','codex'])
            self.assertEqual(len(plan['decisions']),12)
            self.assertEqual(plan['scenes'][0]['route'],'original-motion')
            self.assertEqual(plan['scenes'][0]['sfxPrompt'],'soft paper turn')
            r=execute(plan,Path(d)/'result.mp4')
            self.assertTrue(r['review']['decoded'])
            self.assertEqual(r['project']['clips'][0]['engineMetadata']['templateId'],'original-scene-v1')

    def test_independent_parallel_workers_and_merge(self):
        import threading
        gate=threading.Barrier(2)
        calls=[]
        def ask(provider,prompt,**kw):
            if provider!='codex':
                gate.wait(timeout=5)
                calls.append(provider)
                return {'notes':provider+' handoff'}
            self.assertEqual(set(calls),{'claude','antigravity'})
            self.assertIn('claude handoff',prompt)
            self.assertIn('antigravity handoff',prompt)
            return {'commands':[]}
        self.assertEqual(solve('task',ask,parallel=True),{'commands':[]})
