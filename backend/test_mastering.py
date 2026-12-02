import tempfile,unittest
from pathlib import Path
from engine import ff,probe
from manarah_mastering import measure_audio,mastering,transcode_hardware
class MasteringTest(unittest.TestCase):
    def test_measured_mastering(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d);source=p/'quiet.mp4';out=p/'master.mp4'
            ff(['-f','lavfi','-i','testsrc2=s=320x240:r=30:d=3','-f','lavfi','-i','sine=frequency=440:duration=3','-af','volume=.2','-c:v','libx264','-c:a','aac',str(source)])
            before=source.read_bytes();result=mastering(source,out)
            self.assertTrue(result['before']['measurable']);self.assertTrue(result['after']['measurable'])
            self.assertLess(abs(result['after']['input_i']+16),abs(result['before']['input_i']+16))
            self.assertAlmostEqual(result['duration'],3,delta=.25);self.assertEqual(source.read_bytes(),before)
            second=p/'encoded.mp4';report=transcode_hardware(out,second,'libx264');self.assertEqual(report['encoder'],'libx264')
            with self.assertRaises(ValueError):transcode_hardware(out,p/'invalid.mp4','bad')
if __name__=='__main__':unittest.main()
