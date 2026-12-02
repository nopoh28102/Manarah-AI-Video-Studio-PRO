import tempfile,unittest
from pathlib import Path
from engine import ff
from intelligence import analyze, local_plan, reference_profile
class IntelligenceTest(unittest.TestCase):
    def test_actual_analysis(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/'sample.mp4'
            ff(['-f','lavfi','-i','color=blue:s=320x240:r=30:d=1','-f','lavfi','-i','color=red:s=320x240:r=30:d=1','-filter_complex','[0:v][1:v]concat=n=2:v=1:a=0','-c:v','libx264',str(p)])
            project={'clips':[{'path':str(p),'start':0,'end':2}]}
            obs=analyze(project)
            self.assertEqual(len(obs),1); self.assertTrue(obs[0]['shot_changes'])
            self.assertEqual(local_plan(project,obs)['clips'][0]['end'],2)
            self.assertGreaterEqual(reference_profile(p)['shot_count_estimate'],2)
if __name__=='__main__': unittest.main()
