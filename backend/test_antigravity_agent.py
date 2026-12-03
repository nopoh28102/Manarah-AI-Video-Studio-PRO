import json
import unittest
from unittest.mock import patch
from types import SimpleNamespace
from antigravity_agent import run_task, connection_test, AntigravityError
from orchestrator import invoke_provider
class AntigravityTests(unittest.TestCase):
    def test_stream_and_credentials(self):
        event={'event':'result','result':{'status':'SUCCESS','response':'{"manarah":"ok"}'}}
        with patch('antigravity_agent.tool',return_value='agy.exe'),patch('antigravity_agent.subprocess.run',return_value=SimpleNamespace(returncode=0,stdout=json.dumps(event),stderr='')) as run,patch.dict('os.environ',{'PIXABAY_API_KEY':'secret','GEMINI_API_KEY':'secret'}):
            self.assertTrue(connection_test()['ready'])
            args,kw=run.call_args
            self.assertEqual(args[0][0],'agy.exe')
            self.assertIn('stream-json',args[0])
            self.assertIn('plan',args[0])
            self.assertNotIn('--dangerously-skip-permissions',args[0])
            self.assertNotIn('PIXABAY_API_KEY',kw['env'])
            self.assertNotIn('GEMINI_API_KEY',kw['env'])
            self.assertEqual(json.loads(kw['input'])['event'],'user')
    def test_auth_failure_does_not_leak_secret(self):
        with patch('antigravity_agent.tool',return_value='agy'),patch('antigravity_agent.subprocess.run',return_value=SimpleNamespace(returncode=1,stdout='',stderr='authentication required secret-code')):
            with self.assertRaisesRegex(AntigravityError,'login required') as err:run_task('test')
            self.assertNotIn('secret-code',str(err.exception))
    def test_failure_status_not_success(self):
        event={'event':'result','result':{'status':'WAITING','response':'{"manarah":"ok"}'}}
        with patch('antigravity_agent.tool',return_value='agy'),patch('antigravity_agent.subprocess.run',return_value=SimpleNamespace(returncode=0,stdout=json.dumps(event),stderr='')):
            with self.assertRaises(AntigravityError):connection_test()
    def test_orchestrator_routes_agent(self):
        with patch('antigravity_agent.run_task',return_value={'notes':'test'}) as task:
            self.assertEqual(invoke_provider('antigravity','plan')['notes'],'test')
            task.assert_called_once()
    def test_privacy_guard(self):
        with self.assertRaises(PermissionError):invoke_provider('antigravity','plan',local_only=True)
    def test_legacy_requires_explicit_change(self):
        with self.assertRaisesRegex(ValueError,'replaced'):invoke_provider('gemini','plan')
