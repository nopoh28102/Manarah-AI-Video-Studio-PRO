import os,tempfile,unittest
from pathlib import Path
from unittest.mock import patch
from engine import ff
from creative_core import plan_edit,preferences
from creative_preview import preview
class PreviewTests(unittest.TestCase):
    def test_actual_preview_without_apply(self):
        with tempfile.TemporaryDirectory() as d,patch.dict(os.environ,{'MANARAH_DB':str(Path(d)/'db.sqlite')}):
            root=Path(d);src=root/'src.mp4'
            ff(['-f','lavfi','-i','testsrc2=s=320x240:r=30:d=2','-f','lavfi','-i','sine=frequency=400:duration=2','-c:v','libx264','-c:a','aac',str(src)])
            p={'id':'p','preset':'draft','clips':[{'path':str(src),'start':0,'end':2}]}
            original=src.read_bytes()
            plan=plan_edit(p,'cinematic')
            r=preview(p,plan)
            self.assertEqual(len(r['candidates']),2)
            self.assertTrue(all(Path(x['output']).is_file() for x in r['candidates']))
            self.assertAlmostEqual(r['candidates'][1]['duration'],2,delta=.2)
            self.assertEqual(r['rating']['choice'],'undetermined')
            self.assertEqual(preferences('p')['acceptedEdits'],0)
            self.assertEqual(src.read_bytes(),original)
            with self.assertRaises(ValueError):preview({**p,'title':'changed'},plan)
