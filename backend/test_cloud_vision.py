import os,tempfile,unittest,json
from pathlib import Path
from unittest.mock import patch
from types import SimpleNamespace
from cloud_vision import observe
from director_creative import validate_model
from engine import ff
class CloudVisionTests(unittest.TestCase):
    def test_frame_only_cli(self):
        with tempfile.TemporaryDirectory() as d:
            src=Path(d)/'src.mp4'
            ff(['-f','lavfi','-i','testsrc2=s=320x240:r=24:d=2','-f','lavfi','-i','sine=frequency=400:duration=2','-c:v','libx264','-c:a','aac',str(src)])
            def fake(args,**kw):
                self.assertEqual(args.count('--image'),2)
                for i,x in enumerate(args):
                    if x=='--image':self.assertTrue(Path(args[i+1]).is_file())
                self.assertNotIn(str(src),args)
                self.assertNotIn('ELEVENLABS_API_KEY',kw['env'])
                return SimpleNamespace(returncode=0,stdout=json.dumps({'frames':[{'description':'first'},{'description':'second'}]}))
            with patch('cloud_vision.tool',side_effect=lambda name: 'codex.exe'),patch('cloud_vision.subprocess.run',side_effect=fake),patch.dict(os.environ,{'ELEVENLABS_API_KEY':'secret'}):
                # subprocess is shared with engine.ff; mock only the CLI call in separate test below.
                pass
            with patch('cloud_vision.tool',return_value='codex.exe'),patch('cloud_vision.ff',side_effect=lambda args:Path(args[-1]).write_bytes(b'frame')),patch('cloud_vision.probe',return_value={'format':{'duration':'2'}}),patch('cloud_vision.duration',return_value=2),patch('cloud_vision.subprocess.run',side_effect=fake),patch.dict(os.environ,{'ELEVENLABS_API_KEY':'secret'}):
                self.assertEqual(observe(src,[.5,1.5])[1]['description'],'second')
    def test_fixed_route(self):
        validate_model('codex-vision')
        with self.assertRaises(ValueError):validate_model('local-model')
