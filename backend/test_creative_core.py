import tempfile,os,unittest
from pathlib import Path
from unittest.mock import patch
from creative_core import *
from engine import ff,probe,duration
from timeline_bridge import render_v2
class CreativeCoreTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory(ignore_cleanup_errors=True)
        self.env=patch.dict(os.environ,{'MANARAH_DB':str(Path(self.tmp.name)/'db.sqlite')});self.env.start()
        self.p=migrate_to_v2({'id':'test','preset':'draft','clips':[{'path':'example.mp4','start':0,'end':8}]})
    def tearDown(self):self.env.stop();self.tmp.cleanup()
    def test_transaction(self):
        a=plan_edit(self.p,'cinematic');r=apply_edit(self.p,a,True)
        self.assertTrue(r['project']['colorGrade']['enabled'])
        self.assertFalse(self.p['colorGrade']['enabled'])
        self.assertEqual(preferences('test')['styles'],{'cinematic':1})
        self.assertEqual(preferences('test',True)['acceptedEdits'],0)
    def test_stale_and_no_approval(self):
        a=plan_edit(self.p,'vertical')
        with self.assertRaises(PermissionError):apply_edit(self.p,a)
        with self.assertRaises(ValueError):apply_edit({**self.p,'title':'new'},a,True)
    def test_safe_split(self):
        a=plan_edit(self.p,'split 3')
        r=apply_edit(self.p,a,True)['project']
        self.assertEqual(len(r['clips']),2)
        self.assertEqual(timeline_total_duration(r),8)
    def test_range_protection(self):
        a=[{'op':'remove_range','start':2,'end':4}]
        with self.assertRaises(ValueError):simulate(self.p,a)
        with self.assertRaises(ValueError):simulate({**self.p,'subtitles':'x.srt'},a,False)
        self.assertEqual(timeline_total_duration(simulate(self.p,a,False)),6)
    def test_no_arbitrary_paths(self):
        with self.assertRaises(ValueError):simulate(self.p,[{'op':'text','text':'hi','start':1,'duration':2,'path':'bad'}])
    def test_arabic_search(self):
        self.assertEqual(search_index({'entries':[{'text':'أَلْوَان','start':1},{'text':'other','start':0}]},'الوان')[0]['start'],1)
    def test_real_index_and_export(self):
        d=Path(self.tmp.name);src=d/'src.mp4';srt=d/'words.srt';out=d/'edited.mp4'
        ff(['-f','lavfi','-i','testsrc2=s=320x240:r=24:d=4','-f','lavfi','-i','sine=frequency=400:duration=4','-c:v','libx264','-c:a','aac',str(src)])
        srt.write_text('1\n00:00:01,000 --> 00:00:03,000\nالذاكرة العاملة\n',encoding='utf-8')
        p=migrate_to_v2({'preset':'draft','clips':[{'path':str(src),'start':0,'end':4}],'subtitles':str(srt)})
        original=src.read_bytes();idx=index_video(p)
        self.assertTrue(search_index(idx,'الذاكرة'))
        self.assertEqual(index_video(p),idx)
        a=plan_edit(p,'warm');r=apply_edit(p,a,True)
        render_v2(r['project'],out)
        self.assertAlmostEqual(duration(probe(out)),4,delta=.3)
        self.assertEqual(src.read_bytes(),original)
