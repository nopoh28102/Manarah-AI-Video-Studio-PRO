import unittest
from unittest.mock import patch
from stock_providers import normalize,media_host,search
from scientific_review import review
from manim_explainer import render
class IntegrationsTest(unittest.TestCase):
    def test_pixabay_video(self):
        rows=normalize('pixabay','video',{'hits':[{'id':1,'pageURL':'https://pixabay.com/videos/id-1/','user':'author','tags':'brain','videos':{'medium':{'url':'https://cdn.pixabay.com/video/a.mp4','size':100,'width':1280,'height':720}}}]})
        self.assertEqual(rows[0]['id'],1)
        self.assertEqual(rows[0]['artist'],'author')
    def test_pexels_video(self):
        rows=normalize('pexels','video',{'videos':[{'id':2,'url':'https://www.pexels.com/video/a-2/','user':{'name':'author'},'video_files':[{'file_type':'video/mp4','link':'https://videos.pexels.com/video-files/a.mp4','width':1280,'height':720}]}]})
        self.assertEqual(rows[0]['id'],2)
    def test_reject_host(self):
        self.assertFalse(media_host('pixabay','https://cdn.pixabay.com.evil.org/a.mp4'))
    def test_no_url_leak(self):
        with patch('stock_providers.request',return_value=[{'id':1,'downloadUrl':'https://cdn.pixabay.com/a'}]):
            self.assertNotIn('downloadUrl',search('pixabay','video','brain')['items'][0])
    def test_no_evidence(self):
        self.assertEqual(review('claim','topic',lookup=lambda q:[])['status'],'insufficient_evidence')
    def test_invented_pmid(self):
        papers=[{'id':'123','title':'Study','abstract':'Abstract'}]
        r=review('claim','topic','codex',lookup=lambda q:papers,ask=lambda *a:{'status':'supports','ids':['999']})
        self.assertEqual(r['status'],'human_review_required')
    def test_valid_pmid_never_approval(self):
        papers=[{'id':'123','title':'Study','abstract':'Abstract'}]
        r=review('claim','topic','codex',lookup=lambda q:papers,ask=lambda *a:{'status':'supports','ids':['123']})
        self.assertEqual(r['status'],'ai_supports')
        self.assertTrue(r['reviewRequired'])
    def test_invalid_manim(self):
        with self.assertRaises(ValueError):render('python','title',[],0,10,5,'draft')

    def test_batch_failure_is_not_approval(self):
        from scientific_review import review_batch
        def broken(*args): raise RuntimeError('offline')
        r=review_batch([{'claim':'example claim','query':'example topic'}],review_one=broken)
        self.assertEqual(r['reviews'][0]['status'],'review_failed')
        self.assertTrue(r['reviews'][0]['reviewRequired'])

    def test_manim_real_render_when_enabled(self):
        import os, tempfile
        from pathlib import Path
        from engine import probe
        if os.environ.get('MANARAH_TEST_MANIM')!='1': self.skipTest('Dedicated Manim runtime job')
        with tempfile.TemporaryDirectory() as d, patch.dict(os.environ,{'MANARAH_DB':str(Path(d)/'db.sqlite')}):
            for template in ('process-2d','orbit-3d','network-3d','geometry-3d'):
                r=render(template,'شرح توضيحي',['خطوة أولى','خطوة ثانية'],0,4,3,'draft')
                output=r['scenes'][0]['output']
                self.assertTrue(Path(output).is_file())
                self.assertTrue(any(s['codec_type']=='video' for s in probe(output)['streams']))
