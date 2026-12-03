import tempfile,os,unittest
from pathlib import Path
from unittest.mock import patch
from engine import ff,probe,duration
from timeline_bridge import render_v2,timeline_total_duration
from render_cache import status
class CacheTests(unittest.TestCase):
    def test_reuse_and_invalidation(self):
        with tempfile.TemporaryDirectory() as d,patch.dict(os.environ,{'MANARAH_DB':str(Path(d)/'db.sqlite')}):
            p=Path(d);src=p/'src.mp4'
            ff(['-f','lavfi','-i','testsrc2=s=320x240:r=30:d=3','-c:v','libx264',str(src)])
            project={'preset':'draft','renderCacheEnabled':True,'clips':[{'path':str(src),'start':.5,'end':2.5,'reverse':True}]}
            original=src.read_bytes()
            a=render_v2(project,p/'a.mp4')
            b=render_v2({**project,'title':'new title'},p/'b.mp4')
            c=render_v2({**project,'colorGrade':{'enabled':True,'contrast':1.1}},p/'c.mp4')
            self.assertEqual((a['cacheHits'],b['cacheHits'],c['cacheHits']),(0,1,0))
            self.assertAlmostEqual(a['duration'],2,delta=.15)
            self.assertEqual(src.read_bytes(),original)
            self.assertEqual(status(True)['files'],0)
    def test_mixed_transitions_real_render(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d);src=p/'src.mp4'
            ff(['-f','lavfi','-i','testsrc2=s=320x240:r=30:d=2','-c:v','libx264',str(src)])
            project={'preset':'draft','clips':[{'path':str(src),'start':0,'end':1},{'path':str(src),'start':0,'end':1,'transitionIn':{'type':'fade','duration':.3}},{'path':str(src),'start':0,'end':1}]}
            r=render_v2(project,p/'mixed.mp4')
            self.assertAlmostEqual(timeline_total_duration(project),2.7,delta=.01)
            self.assertAlmostEqual(r['duration'],2.7,delta=.18)
