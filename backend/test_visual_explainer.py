import unittest
from visual_explainer import plan_cues, render_scenes
from unittest.mock import patch
class VisualExplainerTests(unittest.TestCase):
    def test_arabic_timing_and_no_invented_claims(self):
        cues=[{'start':1,'end':4,'text':'الذاكرة العاملة'}, {'start':2,'end':4,'text':'الذاكرة العاملة'},
              {'start':15,'end':19,'text':'تدريب النطق'}, {'start':39,'end':45,'text':'too late'}]
        r=plan_cues(cues,40,8)
        self.assertEqual([x['templateId'] for x in r['scenes']],['scientific-diagram','speech-therapy-articulation'])
        self.assertEqual(r['scenes'][0]['items'],[])
        self.assertTrue(r['reviewRequired'])
    def test_ai_cannot_supply_timing(self):
        r=plan_cues([{'start':2,'end':5,'text':'test'}],10,3,'codex',
            ask=lambda *a:{'scenes':[{'id':0,'start':999,'title':'review','items':['a']}]})
        self.assertEqual(r['scenes'][0]['start'],2)
    def test_invalid_bounds_before_render(self):
        with patch('visual_explainer.hyperframes_create_project') as create:
            with self.assertRaises(ValueError):
                render_scenes([{'start':9,'duration':3,'templateId':'educational-explainer','title':'test'}],10,'draft')
            create.assert_not_called()
    def test_nan(self):
        with self.assertRaises(ValueError): plan_cues([],float('nan'))

    def test_real_render(self):
        import tempfile, os
        from pathlib import Path
        from engine import probe
        with tempfile.TemporaryDirectory() as d, patch.dict(os.environ,{'MANARAH_DB':str(Path(d)/'db.sqlite'),'MANARAH_MOTION_RENDERER':'ffmpeg'}):
            result=render_scenes([{'start':1,'duration':2,'templateId':'scientific-diagram','title':'الذاكرة','items':['الاستقبال','الاحتفاظ']}],5,'draft')
            s=result['scenes'][0]
            self.assertTrue(Path(s['output']).is_file())
            self.assertEqual(s['start'],1)
            self.assertAlmostEqual(s['duration'],2,delta=.2)
            self.assertTrue(any(x['codec_type']=='video' for x in probe(s['output'])['streams']))
