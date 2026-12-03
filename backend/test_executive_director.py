import os,tempfile,unittest
from pathlib import Path
from unittest.mock import patch
from engine import ff,probe
from executive_director import plan_idea,plan_raw,execute,choose_route
class DirectorTests(unittest.TestCase):
    def test_local_script_does_not_invent_numbers(self):
        p=plan_idea('الذاكرة العاملة\nالتدريب على الكلمات','draft')
        self.assertEqual(len(p['scenes']),2)
        self.assertEqual(p['scenes'][0]['narration'],'الذاكرة العاملة')
        self.assertEqual(p['scenes'][0]['items'],[])
    def test_route(self):
        s={'templateId':'scientific-diagram','items':['a'],'duration':4}
        self.assertEqual(choose_route(s,True,False),'manim-2d')
        self.assertEqual(choose_route(s,False,False),'motion')
    def test_idea_real_output_and_editable_project(self):
        with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as d,patch.dict(os.environ,{'MANARAH_DB':str(Path(d)/'db.sqlite'),'MANARAH_MOTION_RENDERER':'ffmpeg'}):
            p=plan_idea('تعلم النطق','draft')
            p['scenes'][0].update(duration=3,route='original-motion')
            out=Path(d)/'idea.mp4'
            r=execute(p,out)
            self.assertTrue(r['review']['decoded'])
            self.assertEqual(len(r['project']['clips']),1)
            self.assertEqual(r['project']['clips'][0]['engineMetadata']['templateId'],'original-scene-v1')
            self.assertTrue(Path(r['project']['subtitles']).is_file())
            self.assertTrue(Path(r['manifest']).is_file())
            self.assertEqual(r['taskGraph']['status'],'completed')
            self.assertTrue(all(t['status'] in ('completed','skipped','review_required') for t in r['taskGraph']['tasks']))
    def test_raw_timed_overlay_keeps_source(self):
        with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as d,patch.dict(os.environ,{'MANARAH_DB':str(Path(d)/'db.sqlite'),'MANARAH_MOTION_RENDERER':'ffmpeg'}):
            src=Path(d)/'src.mp4';srt=Path(d)/'src.srt'
            ff(['-f','lavfi','-i','testsrc2=s=320x240:r=30:d=5','-f','lavfi','-i','sine=frequency=400:duration=5','-c:v','libx264','-c:a','aac',str(src)])
            srt.write_text('1\n00:00:01,000 --> 00:00:04,000\nالذاكرة العاملة\n',encoding='utf-8')
            original=src.read_bytes()
            p=plan_raw({'clips':[{'path':str(src),'start':0,'end':5}],'preset':'draft','subtitles':str(srt)},'شرح',trim=True)
            self.assertEqual(len(p['scenes']),1)
            p['scenes'][0]['route']='motion'
            r=execute(p,Path(d)/'raw.mp4')
            self.assertTrue(r['review']['decoded'])
            self.assertEqual(r['project']['layers'][0]['start'],1)
            self.assertEqual(src.read_bytes(),original)
            self.assertEqual(r['project']['clips'][0]['path'],str(src))

    def test_credentials_scoped(self):
        from executive_director import scoped_keys
        with patch.dict(os.environ,{'PIXABAY_API_KEY':'private','ELEVENLABS_API_KEY':'voice'}):
            with scoped_keys(('PIXABAY_API_KEY',),{'PIXABAY_API_KEY':'private'}):
                self.assertEqual(os.environ['PIXABAY_API_KEY'],'private')
                self.assertNotIn('ELEVENLABS_API_KEY',os.environ)
            self.assertEqual(os.environ['ELEVENLABS_API_KEY'],'voice')
    def test_creative_invalid_model(self):
        from director_creative import validate_model
        with self.assertRaises(ValueError):validate_model('example-cloud')

    def test_camera_track_and_stale_crop(self):
        from director_camera import build_track,crop_filter
        rows=[{'time':i+.5,'x':.4+i*.02,'y':.4,'w':.08,'h':.12,'aspect':16/9} for i in range(4)]
        track=build_track(rows,[r['time'] for r in rows],0,4,'portrait',9/16)
        self.assertIsNotNone(track)
        clip={'start':0,'end':4,'cameraTrack':track}
        self.assertIn('crop=',crop_filter(clip,'portrait',360,640)[1])
        self.assertIsNone(crop_filter({**clip,'end':3},'portrait',360,640))
        rows.append({'time':2,'multiple':True})
        self.assertIsNone(build_track(rows,[.5,1.5,2.5,3.5],0,4,'portrait',9/16))
    def test_camera_filter_real_render(self):
        from director_camera import crop_filter
        with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as d:
            clip={'start':0,'end':2,'cameraTrack':{'sourceStart':0,'sourceEnd':2,'preset':'draft','points':[{'time':0,'x':.4,'y':.4},{'time':1,'x':.5,'y':.5},{'time':2,'x':.6,'y':.5}]}}
            dest=Path(d)/'camera.mp4'
            ff(['-f','lavfi','-i','testsrc2=s=320x240:r=24:d=2','-vf',','.join(crop_filter(clip,'draft',320,180)),'-c:v','libx264',str(dest)])
            self.assertTrue(dest.is_file())

    def test_blueprint_bridge_and_opus_route(self):
        from executive_director import plan_blueprint
        p=plan_blueprint({'title':'test','scenes':[{'title':'intro','templateId':'intro-opener','seconds':3}]},'draft')
        self.assertEqual(p['scenes'][0]['route'],'auto')
        self.assertEqual(choose_route(p['scenes'][0],False,True),'opus-title')

    def test_multi_engine_real_manim_motion_audio_captions(self):
        if os.environ.get('MANARAH_TEST_MANIM')!='1':self.skipTest('Dedicated Manim runtime job')
        with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as d,patch.dict(os.environ,{'MANARAH_DB':str(Path(d)/'db.sqlite'),'MANARAH_MOTION_RENDERER':'ffmpeg'}):
            p=plan_idea('فكرة أولى\nفكرة ثانية','draft')
            p['scenes'][0].update(route='motion',duration=3)
            p['scenes'][1].update(route='manim-network',duration=3)
            out=Path(d)/'hybrid.mp4'
            r=execute(p,out,music=True,sfx=True)
            self.assertTrue(r['review']['decoded'])
            self.assertEqual(len(r['project']['clips']),2)
            self.assertTrue(any(x.get('renderer')=='manim' for x in r['directorLog']))
            self.assertTrue(Path(r['project']['music']).is_file())
            self.assertTrue(any(x['kind']=='audio' for x in r['project']['layers']))
            self.assertTrue(Path(r['project']['subtitles']).is_file())
            self.assertGreater(r['duration'],5.7)
