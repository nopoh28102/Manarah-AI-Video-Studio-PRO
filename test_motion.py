import tempfile, unittest
from pathlib import Path
from motion import create_motion
from engine import probe
class MotionTest(unittest.TestCase):
    def test_animated_cards(self):
        with tempfile.TemporaryDirectory() as d:
            out=Path(d)/'cards.mp4'; r=create_motion(['منارة','تعلم وتطور'],out,'draft',2)
            self.assertAlmostEqual(r['duration'],4,delta=.15)
            self.assertEqual(r['scenes'],2)
            self.assertEqual(next(s['width'] for s in probe(out)['streams'] if s['codec_type']=='video'),640)
            with self.assertRaises(ValueError): create_motion([],out)
if __name__=='__main__': unittest.main()
