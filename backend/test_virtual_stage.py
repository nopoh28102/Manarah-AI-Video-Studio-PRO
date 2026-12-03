import unittest,tempfile,os
from pathlib import Path
from unittest.mock import patch
from virtual_stage import validate,render
from engine import probe,duration
class StageTests(unittest.TestCase):
    def test_validation(self):
        s=validate({'preset':'draft','duration':2,'camera':'orbit','gesture':'explain'})
        self.assertEqual(s['camera'],'orbit')
        for bad in [{'duration':9},{'script':'bad'},{'camera':'bad'}]:
            with self.assertRaises(ValueError):validate({**s,**bad})
    def test_real_blender_stage(self):
        if os.environ.get('MANARAH_TEST_BLENDER_STAGE')!='1':self.skipTest('Dedicated Blender CPU reference job')
        with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as d,patch.dict(os.environ,{'MANARAH_DB':str(Path(d)/'db.sqlite')}):
            from executive_director import plan_idea,execute
            p=plan_idea('Stage demo','draft')
            p['scenes'][0].update(route='virtual-stage',duration=2,virtualStage={'camera':'orbit','shot':'medium','gesture':'explain'})
            r=execute(p,Path(d)/'output.mp4')
            self.assertTrue(r['review']['decoded'])
            m=r['project']['clips'][0]['engineMetadata']
            self.assertEqual(m['templateId'],'virtual-stage-v1')
            self.assertTrue(Path(m['editableProps']['blend']).is_file())
            self.assertAlmostEqual(duration(probe(r['output'])),2,delta=.15)
