import tempfile,unittest
from pathlib import Path
from engine import ff,probe
from light_matte import composite,model_check
class MatteTests(unittest.TestCase):
    def test_real_mask_composite(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d);(p/'frames').mkdir();(p/'masks').mkdir()
            ff(['-f','lavfi','-i','color=red:s=160x90:r=8:d=1','-threads','1',str(p/'frames'/'frame-%05d.png')])
            ff(['-f','lavfi','-i','color=white:s=160x90:r=8:d=1','-vf','format=gray','-threads','1',str(p/'masks'/'frame-%05d.png')])
            r=composite(p,1,'#102235')
            self.assertAlmostEqual(r['duration'],1,delta=.2)
            self.assertTrue(Path(r['matte']).is_file())
            self.assertTrue(any(s['codec_type']=='video' for s in probe(r['output'])['streams']))
    def test_wrong_model_rejected(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/'wrong.onnx';p.write_bytes(b'wrong')
            with self.assertRaises(ValueError):model_check(p)
