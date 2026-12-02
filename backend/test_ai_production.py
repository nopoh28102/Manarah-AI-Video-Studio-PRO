import tempfile,unittest
from pathlib import Path
from unittest.mock import patch
from engine import ff
from ai_production import team_plan,semantic_context,executable_plan,quality_repair
class AITest(unittest.TestCase):
    def test_team_and_render(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d);src=root/'src.mp4';out=root/'out.mp4'
            ff(['-f','lavfi','-i','testsrc2=s=320x180:r=30:d=3','-c:v','libx264',str(src)])
            project={'clips':[{'path':str(src),'start':0,'end':3}],'layers':[],'preset':'draft'}
            calls=[]
            def fake(provider,prompt,model):
                calls.append(provider)
                if len(calls)==8:return {'notes':'Keep coherent material','clips':[{'index':0,'start':.5,'end':2.5}],'settings':{'grade':True,'title':'منارة'}}
                return {'notes':'Reviewed evidence'}
            plan=team_plan(project,'Educational video',ask=fake)
            self.assertEqual(len(plan['decisions']),8);self.assertEqual(calls,['claude','codex']*4)
            self.assertEqual(plan['project']['clips'][0]['start'],.5)
            self.assertTrue(plan['project']['grade'])
            self.assertEqual(len(plan['evidence']['clips'][0]['sample_times']),1)
            result=quality_repair(plan['project'],out)
            self.assertTrue(result['review']['decoded']);self.assertAlmostEqual(result['duration'],2,delta=.3)
            with self.assertRaises(ValueError):executable_plan(project,{'clips':[{'index':0,'start':0,'end':99}]})
            with self.assertRaises(ValueError):executable_plan({**project,'subtitles':'timed.srt'},plan['plan'])
if __name__=='__main__':unittest.main()
