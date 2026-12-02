import tempfile,unittest
from pathlib import Path
from captions import retime,read_srt,save_srt
class CaptionsTest(unittest.TestCase):
    def test_real_srt_roundtrip_and_reordered_cuts(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/'in.srt';q=Path(d)/'out.srt'
            cues=[{'start':1,'end':3,'text':'منارة'},{'start':5,'end':7,'text':'تعلم'}]
            save_srt(cues,p);out=retime(read_srt(p),[(5,6),(2,4)])
            save_srt(out,q)
            self.assertEqual(read_srt(q),[{'start':0.,'end':1.,'text':'تعلم'},{'start':1.,'end':2.,'text':'منارة'}])
            with self.assertRaises(ValueError):save_srt(cues,q)
if __name__=='__main__':unittest.main()
