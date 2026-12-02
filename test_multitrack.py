import tempfile, unittest
from pathlib import Path
from engine import ff,probe
from multitrack import export_multitrack,layers
class MultiTest(unittest.TestCase):
    def test_timed_audio_and_video_layers(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d); base=p/'base.mp4'; overlay=p/'overlay.mp4'; audio=p/'tone.wav'; out=p/'result.mp4'
            ff(['-f','lavfi','-i','color=c=blue:s=320x240:r=30:d=3','-c:v','libx264',str(base)])
            ff(['-f','lavfi','-i','color=c=red:s=160x120:r=30:d=1','-c:v','libx264',str(overlay)])
            ff(['-f','lavfi','-i','sine=frequency=440:duration=1',str(audio)])
            project={'preset':'draft','clips':[{'path':str(base),'start':0,'end':3}],'layers':[{'kind':'overlay','path':str(overlay),'start':.5,'duration':1,'width':.5,'x':0,'y':0},{'kind':'audio','path':str(audio),'start':1,'duration':1,'volume':.8}]}
            before=base.read_bytes(); report=export_multitrack(project,out)
            self.assertAlmostEqual(report['duration'],3,delta=.3); self.assertTrue(any(x['codec_type']=='audio' for x in probe(out)['streams'])); self.assertEqual(before,base.read_bytes())
            # Inspect actual composite pixel, not just the existence of a file.
            import subprocess
            from engine import tool
            pixel=subprocess.check_output([tool('ffmpeg'),'-v','error','-ss','0.8','-i',str(out),'-frames:v','1','-vf','crop=2:2:20:20,format=rgb24','-f','rawvideo','-'])
            self.assertGreater(pixel[0],pixel[2]+50)
            with self.assertRaises(ValueError): layers({'layers':[{'kind':'audio','path':str(audio),'start':2.9,'duration':1}]},3)
if __name__=='__main__': unittest.main()
