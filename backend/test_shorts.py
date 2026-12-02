import tempfile,unittest
from pathlib import Path
from captions import save_srt
from engine import ff,probe
from manarah_shorts import suggest_shorts,export_short
class ShortsTest(unittest.TestCase):
    def test_candidate_selection_and_real_export(self):
        cues=[{'start':0,'end':2,'text':'كيف نتعلم مهارة جديدة؟'},{'start':2,'end':4,'text':'هذه طريقة سهلة ومفيدة.'},{'start':5,'end':7,'text':'مثال عملي مهم للأطفال.'},{'start':7,'end':9,'text':'كرر النشاط مرة أخرى.'}]
        result=suggest_shorts(cues,9,3,5,2)
        self.assertEqual(len(result),2);self.assertTrue(all(3<=r['duration']<=5 for r in result))
        self.assertTrue(result[0]['end']<=result[1]['start'] or result[1]['end']<=result[0]['start'])
        with tempfile.TemporaryDirectory() as d:
            p=Path(d);src=p/'src.mp4';srt=p/'src.srt';out=p/'short.mp4'
            ff(['-f','lavfi','-i','color=blue:s=320x180:r=30:d=3','-c:v','libx264',str(src)])
            save_srt(cues[:1],srt);before=src.read_bytes()
            report=export_short(src,srt,0,2,out,'cover',.5)
            v=next(s for s in probe(out)['streams'] if s['codec_type']=='video')
            self.assertEqual((v['width'],v['height']),(1080,1920));self.assertAlmostEqual(report['duration'],2,delta=.3);self.assertEqual(src.read_bytes(),before)
if __name__=='__main__':unittest.main()
