import tempfile,unittest
from pathlib import Path
from engine import ff
from artistic_review import safe_adjust,review_loop
class ReviewTest(unittest.TestCase):
    def test_bounded_comparison_real_render_mock_model(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d);src=p/'src.mp4';out=p/'out.mp4'
            ff(['-f','lavfi','-i','color=blue:s=320x180:r=30:d=2','-c:v','libx264',str(src)])
            project={'clips':[{'path':str(src),'start':0,'end':2}],'layers':[],'preset':'draft','grade':False}
            calls=[]
            def ask(provider,prompt,model):
                calls.append(prompt)
                return {'notes':'Try mild grade','settings':{'grade':True}} if len(calls)==1 else {'choice':'after','reason':'Preferred grade'}
            result=review_loop(project,'Educational video','codex-vision',out,ask=ask,observe=lambda *args:'Blue frame')
            self.assertEqual(result['comparison']['choice'],'after');self.assertTrue(result['project']['grade'])
            self.assertTrue(result['human_approval_required']);self.assertTrue(out.is_file())
            self.assertAlmostEqual(result['duration'],2,delta=.25);self.assertFalse(project['grade'])
            with self.assertRaises(ValueError):safe_adjust(project,{'clips':[]})
if __name__=='__main__':unittest.main()
