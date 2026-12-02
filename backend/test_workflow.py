import tempfile,unittest,subprocess
from pathlib import Path
from engine import ff,probe,tool
from manarah_workflow import preview,template,prepare,batch
class WorkflowTest(unittest.TestCase):
    def test_template_and_composite_proxy(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d); src=p/'src.mp4'; over=p/'over.mp4'; out=p/'preview.mp4'
            ff(['-f','lavfi','-i','color=blue:s=320x240:r=30:d=3','-c:v','libx264',str(src)])
            ff(['-f','lavfi','-i','color=red:s=160x120:r=30:d=2','-c:v','libx264',str(over)])
            project={'clips':[{'path':str(src),'start':0,'end':3}],'layers':[{'kind':'overlay','path':str(over),'start':.5,'duration':2,'width':.3,'x':0,'y':0,'end_x':.5,'end_y':0}]}
            styled=template(project,'reels');self.assertEqual(styled['preset'],'portrait');self.assertNotIn('preset',project)
            report=preview({**project,'preset':'landscape'},out);self.assertAlmostEqual(report['duration'],3,delta=.3)
            v=next(s for s in probe(out)['streams'] if s['codec_type']=='video');self.assertEqual(v['width'],640)
            # Sample within the blue base (80px pillarbox at 640x360), not black padding.
            # The moving red overlay covers x=100 early but not late.
            def pixel(t):
                return subprocess.check_output([tool('ffmpeg'),'-v','error','-ss',str(t),'-i',str(out),'-frames:v','1','-vf','crop=2:2:100:20,format=rgb24','-f','rawvideo','-'])
            early=pixel(.65);late=pixel(2)
            self.assertGreater(early[0],early[2]+40);self.assertGreater(late[2],late[0]+40)
            with self.assertRaises(ValueError):prepare(project,'','local')
            with self.assertRaises(ValueError):batch(project,[{'preset':'portrait','output':str(out)}])
if __name__=='__main__':unittest.main()
