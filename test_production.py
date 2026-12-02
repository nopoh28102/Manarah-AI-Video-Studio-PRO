import tempfile, unittest
from pathlib import Path
from engine import ff
from production import process_clip, inspect_media, local_url, new_output
class ProductionTest(unittest.TestCase):
    def test_real_effect_and_quality(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d); src=p/'src.mp4'; dest=p/'denoise.mp4'
            ff(['-f','lavfi','-i','testsrc2=s=320x240:r=30:d=2','-f','lavfi','-i','sine=frequency=400:duration=2','-c:v','libx264','-c:a','aac',str(src)])
            original=src.read_bytes()
            result=process_clip(src,dest,'denoise')
            self.assertAlmostEqual(result['duration'],2,delta=.2)
            report=inspect_media(dest)
            self.assertTrue(report['decoded']); self.assertTrue(report['has_audio'])
            self.assertEqual(src.read_bytes(),original)
            with self.assertRaises(FileExistsError): process_clip(src,dest,'denoise')
    def test_invalid_port(self):
        with self.assertRaises(ValueError): local_url(99999,'/prompt')
        self.assertEqual(local_url(8188,'/prompt'),'http://127.0.0.1:8188/prompt')
if __name__=='__main__': unittest.main()
