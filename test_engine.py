import tempfile, unittest
from pathlib import Path
from engine import ff, render, probe, silence, speech_ranges, apply_plan, save_project

class EngineTest(unittest.TestCase):
    def test_real_render(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d); a=p/'a.mp4'; b=p/'b.mp4'; m=p/'music.wav'; out=p/'out.mp4'; s=p/'captions.srt'
            ff(['-f','lavfi','-i','testsrc2=s=320x240:r=30:d=2','-f','lavfi','-i','sine=frequency=440:duration=2','-c:v','libx264','-c:a','aac',str(a)])
            ff(['-f','lavfi','-i','color=c=blue:s=320x240:r=30:d=2','-c:v','libx264',str(b)])
            ff(['-f','lavfi','-i','sine=frequency=220:duration=1',str(m)])
            s.write_text('1\n00:00:00,000 --> 00:00:01,000\nمنارة - اختبار\n',encoding='utf-8')
            project={'clips':[{'path':str(a),'start':.2,'end':1.2},{'path':str(b),'start':0,'end':1.5}], 'preset':'draft','title':'منارة','music':str(m),'subtitles':str(s),'grade':True}
            original=a.read_bytes(); info=render(project,out)
            self.assertTrue(info['decoded']); self.assertAlmostEqual(info['duration'],2.5,delta=.25)
            streams=probe(out)['streams']; self.assertTrue(any(x['codec_type']=='audio' for x in streams)); self.assertEqual(next(x['width'] for x in streams if x['codec_type']=='video'),640)
            self.assertEqual(a.read_bytes(),original)
            with self.assertRaises(ValueError): render(project,a)
            with self.assertRaises(ValueError): apply_plan(project,{'clips':[{'index':0,'start':0,'end':1}]})
            self.assertEqual(len(apply_plan(project,{'clips':[{'index':1,'start':0,'end':1}]})['clips']),1)
            self.assertEqual(silence(b),[])
            save_project(p/'project.json',project); self.assertTrue((p/'project.json').exists())
    def test_ranges(self):
        self.assertEqual(speech_ranges(0,10,[(2,4),(6,8)],0),[(0,2),(4,6),(8,10)])
        self.assertEqual(speech_ranges(0,1,[(0,1)],0),[])
if __name__=='__main__': unittest.main()
