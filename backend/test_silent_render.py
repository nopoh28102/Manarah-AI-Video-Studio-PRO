import tempfile,unittest
from pathlib import Path
from engine import ff,probe,render
class SilentTest(unittest.TestCase):
    def test_silent_tracks_and_silent_music(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d);source=p/'silent.mp4';music=p/'silent.wav';out=p/'result.mp4';out2=p/'result2.mp4'
            ff(['-f','lavfi','-i','color=blue:s=320x180:r=30:d=2','-f','lavfi','-i','anullsrc=r=48000:cl=stereo:d=2','-c:v','libx264','-c:a','aac',str(source)])
            ff(['-f','lavfi','-i','anullsrc=r=48000:cl=stereo:d=1','-c:a','pcm_s16le',str(music)])
            project={'clips':[{'path':str(source),'start':0,'end':1.5}],'preset':'draft','clean_audio':False}
            for output,settings in [(out,project),(out2,{**project,'music':str(music)})]:
                result=render(settings,output);self.assertTrue(result['decoded']);self.assertAlmostEqual(result['duration'],1.5,delta=.3)
if __name__=='__main__':unittest.main()
