import unittest,json
from unittest.mock import patch
from engine_registry import readiness
class RegistryTest(unittest.TestCase):
    def test_discovery_routes(self):
        def mock(port,endpoint,**kw):
            if port==11434:return json.dumps({'models':[{'name':'local-model'}]}).encode()
            if port==8188:return b'{"system":{}}'
            raise OSError('offline')
        with patch('engine_registry.extended_inventory',return_value={'ffmpeg':'x','ffprobe':'y','codex':'z'}),patch('engine_registry.speech_status',return_value={'ready':False}):
            r=readiness(mock)
        self.assertTrue(r['routes']['local_edit']);self.assertFalse(r['routes']['local_text_agent']);self.assertFalse(r['routes']['mesh_generation']);self.assertEqual(r['cli']['codex']['authentication'],'not tested')
if __name__=='__main__':unittest.main()
