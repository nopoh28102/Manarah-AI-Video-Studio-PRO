import tempfile,unittest,subprocess
from pathlib import Path
from engine import ff,tool,probe
from character_studio import animate_character,replace_tokens
class CharacterTest(unittest.TestCase):
    def test_real_audio_reactive_shot(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d);closed=root/'closed.png';opened=root/'opened.png';audio=root/'sound.wav';out=root/'shot.mp4'
            for p,c in [(closed,'blue'),(opened,'red')]:
                ff(['-f','lavfi','-i',f'color={c}:s=320x180','-frames:v','1','-threads','1',str(p)])
            ff(['-f','lavfi','-i','sine=frequency=440:sample_rate=16000:duration=1','-f','lavfi','-i','anullsrc=r=16000:cl=mono:d=1','-filter_complex','[0:a][1:a]concat=n=2:v=0:a=1','-c:a','pcm_s16le',str(audio)])
            result=animate_character(closed,opened,audio,out,'draft',.035)
            self.assertAlmostEqual(result['duration'],2,delta=.15);self.assertGreater(result['mouth_intervals'],0)
            def pixel(t):return subprocess.check_output([tool('ffmpeg'),'-v','error','-ss',str(t),'-i',str(out),'-frames:v','1','-vf','crop=2:2:320:180,format=rgb24','-f','rawvideo','-'])
            active,quiet=pixel(.4),pixel(1.4)
            self.assertGreater(active[0],active[2]+50);self.assertGreater(quiet[2],quiet[0]+50)
    def test_graph_tokens(self):
        graph={'1':{'inputs':{'image':'__MANARAH_REFERENCE__','text':'__MANARAH_PROMPT__'}}}
        result=replace_tokens(graph,{'__MANARAH_REFERENCE__':'a.png','__MANARAH_PROMPT__':'wave'})
        self.assertEqual(result['1']['inputs']['image'],'a.png')
        self.assertEqual(graph['1']['inputs']['image'],'__MANARAH_REFERENCE__')
        with self.assertRaises(ValueError):replace_tokens({}, {'__MANARAH_REFERENCE__':'x'})
if __name__=='__main__':unittest.main()
