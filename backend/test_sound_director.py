import unittest,tempfile,zipfile
from pathlib import Path
from unittest.mock import patch
from engine import ff,probe,duration
from sound_director import settings,require_flags,safe_tracks,apply,preflight
from timeline_bridge import migrate_to_v2

class SoundDirectorTests(unittest.TestCase):
    def test_explicit_paid_approval(self):
        with self.assertRaises(PermissionError):settings({'mode':'compose'})
        self.assertEqual(settings(None)['mode'],'local')
    def test_old_cli_missing_flags(self):
        with patch('sound_director.command',return_value='--prompt --output'):
            with self.assertRaises(RuntimeError):require_flags(['music','compose'],['--force-instrumental'])
    def test_stems_real_audio_and_no_zip_traversal(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d);a=p/'a.wav';archive=p/'tracks.zip'
            ff(['-f','lavfi','-i','sine=frequency=300:duration=3','-c:a','pcm_s16le',str(a)])
            with zipfile.ZipFile(archive,'w') as z:
                z.write(a,'../music.wav');z.write(a,'nested/sfx.wav');z.writestr('../outside.txt','bad')
            tracks=safe_tracks(archive,p,3)
            self.assertEqual(set(tracks),{'music','sfx'})
            self.assertAlmostEqual(duration(probe(tracks['music'])),3,delta=.1)
            self.assertFalse((p.parent/'outside.txt').exists())
    def test_duplicate_stems_rejected(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d);z=p/'bad.zip'
            with zipfile.ZipFile(z,'w') as f:
                f.writestr('music.mp3','x');f.writestr('nested/music.wav','y')
            with self.assertRaises(RuntimeError):safe_tracks(z,p,3)
    def test_compose_effect_cache_and_separate_tracks(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d);a=p/'sound.wav'
            ff(['-f','lavfi','-i','sine=frequency=300:duration=1','-c:a','pcm_s16le',str(a)])
            project=migrate_to_v2({'clips':[{'path':'unused.mp4','start':0,'end':5}]})
            opts=settings({'mode':'compose','approved':True,'maxEffects':2})
            with patch('sound_director.compose',return_value=a),patch('sound_director.sound_effect',return_value=a) as gen:
                r=apply(project,p,opts,True,True,[(1,'pop_soft',.1),(3,'pop_soft',.1),(4,'pop_soft',.1)],'brief')
                gen.assert_called_once()
            self.assertEqual(r['effects'],2)
            self.assertTrue(project['audioMaster']['ducking'])
            self.assertEqual(project['layers'][0]['trackId'],'trk-ai-sfx')
            self.assertEqual(project['layers'][1]['start'],3)
    def test_existing_music_preserved(self):
        with self.assertRaises(ValueError):preflight({'music':'existing.wav'},settings({'mode':'compose','approved':True}),True,False)

    def test_account_voice_library(self):
        from sound_director import account_voices
        with patch('sound_director.command',return_value='{"voices":[{"voice_id":"id_1","name":"Narrator","category":"premade"},{"voice_id":"../bad","name":"Bad"}]}'):
            self.assertEqual(account_voices()['voices'],[{'id':'id_1','name':'Narrator','category':'premade'}])
    def test_design_requires_consent(self):
        from sound_director import design_voice
        with self.assertRaises(PermissionError):design_voice('description','preview',Path('.'))
    def test_video_reference_is_silent_and_real_mix(self):
        from sound_director import video_score
        from timeline_bridge import render_v2
        with tempfile.TemporaryDirectory() as d:
            p=Path(d);src=p/'raw.mp4';stem=p/'stem.wav';stage=p/'job';stage.mkdir()
            ff(['-f','lavfi','-i','testsrc2=s=320x240:r=30:d=4','-f','lavfi','-i','sine=frequency=400:duration=4','-c:v','libx264','-c:a','aac',str(src)])
            ff(['-f','lavfi','-i','sine=frequency=220:duration=4','-c:a','pcm_s16le',str(stem)])
            original=src.read_bytes()
            project=migrate_to_v2({'preset':'draft','clips':[{'path':str(src),'start':0,'end':4}]})
            def fake(args,timeout=600):
                upload=Path(args[args.index('--videos')+1])
                self.assertFalse(any(x['codec_type']=='audio' for x in probe(upload)['streams']))
                archive=Path(args[args.index('--output')+1])
                with zipfile.ZipFile(archive,'w') as z:z.write(stem,'music.wav');z.write(stem,'sfx.wav')
                return ''
            with patch('sound_director.command',side_effect=fake):
                r=apply(project,stage,settings({'mode':'video','approved':True}),True,True,[],'documentary')
            self.assertEqual(r['effects'],1)
            self.assertEqual(project['layers'][0]['start'],0)
            out=p/'mixed.mp4';render_v2(project,out)
            self.assertAlmostEqual(duration(probe(out)),4,delta=.3)
            self.assertTrue(any(s['codec_type']=='audio' for s in probe(out)['streams']))
            self.assertEqual(src.read_bytes(),original)

    def test_custom_effect_prompt(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d);a=p/'effect.wav'
            ff(['-f','lavfi','-i','sine=frequency=300:duration=1','-c:a','pcm_s16le',str(a)])
            project=migrate_to_v2({'clips':[{'path':'unused.mp4','start':0,'end':5}]})
            with patch('sound_director.sound_effect',return_value=a) as gen:
                apply(project,p,settings({'mode':'compose','approved':True}),False,True,[(1,'pop_soft',.1,'gentle page turn')],'brief')
                self.assertEqual(gen.call_args.args[1],'gentle page turn')
