import tempfile,unittest
from pathlib import Path
from unittest.mock import patch
from engine import ff
from executive_director import plan_idea
from pipeline_preflight import inspect
class PipelineTests(unittest.TestCase):
    def test_mixed_routes_and_recorded_voice(self):
        with tempfile.TemporaryDirectory() as d:
            p=plan_idea('First\nSecond','draft')
            a=Path(d)/'voice.wav'
            ff(['-f','lavfi','-i','sine=frequency=300:duration=3','-c:a','pcm_s16le',str(a)])
            p['scenes'][0].update(route='virtual-stage',audio=str(a),duration=2)
            p['scenes'][1].update(route='original-motion',duration=3)
            with patch('pipeline_preflight.tool',return_value='blender'):
                r=inspect(p,'voice123',auto_design=True,quality_mode='cloud',quality_calls=4)
            self.assertTrue(r['ready']);self.assertEqual(r['voiceRequests'],1)
            self.assertEqual(r['designRequestsUpperBound'],1);self.assertEqual(r['qualityCallsBudget'],4)
            self.assertAlmostEqual(r['estimatedSeconds'],6.15)
    def test_missing_assets(self):
        p=plan_idea('First','draft');p['scenes'][0]['route']='character-2d'
        r=inspect(p)
        self.assertFalse(r['ready']);self.assertGreaterEqual(len(r['scenes'][0]['errors']),3)
