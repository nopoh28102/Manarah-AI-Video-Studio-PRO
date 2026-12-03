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
