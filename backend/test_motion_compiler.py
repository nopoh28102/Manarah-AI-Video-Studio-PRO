import tempfile,os,unittest
from pathlib import Path
from unittest.mock import patch
from motion_compiler import starter,validate,ass,render
from engine import probe,ff
class MotionCompilerTests(unittest.TestCase):
    def test_real_compilation(self):
        with tempfile.TemporaryDirectory() as d,patch.dict(os.environ,{'MANARAH_DB':str(Path(d)/'db.sqlite')}):
            s=starter('شرح الذاكرة',['استقبال المعلومات','الاحتفاظ بها'],'draft',3)
            r=render(s)
            self.assertAlmostEqual(r['duration'],3,delta=.1)
            self.assertTrue(Path(r['engineMetadata']['projectPath'],'scene.json').is_file())
            self.assertTrue(any(x['codec_type']=='video' for x in probe(r['output'])['streams']))
            # Different sampled frames demonstrate actual motion, not static output.
            a=Path(d)/'a.png';b=Path(d)/'b.png'
            ff(['-ss','0.15','-i',r['output'],'-frames:v','1',str(a)])
            ff(['-ss','1.4','-i',r['output'],'-frames:v','1',str(b)])
            self.assertNotEqual(a.read_bytes(),b.read_bytes())
    def test_reject_code_and_nan(self):
        s=starter('title',[],'draft',3);s['elements'][0]['path']='external.svg'
        with self.assertRaises(ValueError):validate(s)
        del s['elements'][0]['path'];s['elements'][0]['keyframes'][0]['x']=float('nan')
        with self.assertRaises(ValueError):validate(s)
    def test_escape_ass(self):
        s=starter(r'{\pos(10,10)}',[],'draft',3)
        self.assertNotIn(r'{\pos(10,10)}',ass(s))
