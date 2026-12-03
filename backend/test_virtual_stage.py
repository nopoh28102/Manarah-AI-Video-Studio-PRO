import unittest,tempfile,os
from pathlib import Path
from unittest.mock import patch
from virtual_stage import validate,render
from engine import probe,duration
class StageTests(unittest.TestCase):
    def test_validation(self):
        s=validate({'preset':'draft','duration':2,'camera':'orbit','gesture':'explain'})
        self.assertEqual(s['camera'],'orbit')
        for bad in [{'duration':9},{'script':'bad'},{'camera':'bad'}]:
            with self.assertRaises(ValueError):validate({**s,**bad})
    def test_real_blender_stage(self):
        if os.environ.get('MANARAH_TEST_BLENDER_STAGE')!='1':self.skipTest('Dedicated Blender CPU reference job')
        with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as d,patch.dict(os.environ,{'MANARAH_DB':str(Path(d)/'db.sqlite')}):
            from executive_director import plan_idea,execute
            from engine import ff
            p=plan_idea('Stage demo\nMotion demo','draft')
            p['scenes'][0].update(route='virtual-stage',duration=2,virtualStage={'camera':'orbit','shot':'medium','gesture':'explain'})
            audio=Path(d)/'narration.wav'
            ff(['-f','lavfi','-i','sine=frequency=200:duration=2.5','-c:a','pcm_s16le',str(audio)])
            p['scenes'][0]['audio']=str(audio)
            p['scenes'][1].update(route='original-motion',duration=3)
            calls=[]
            def fake_voice(text,voice,path):
                calls.append((text,voice))
                ff(['-f','lavfi','-i','sine=frequency=250:duration=1.5','-c:a','libmp3lame',str(path)])
            with patch.dict(os.environ,{'ELEVENLABS_API_KEY':''}),patch('advanced.eleven_cli_voice',side_effect=fake_voice):
                r=execute(p,Path(d)/'output.mp4',voice='test_voice',music=True,sfx=True,quality_options={'approved':True,'mode':'local','maxScenes':1,'maxCalls':0})
            self.assertEqual(calls,[('Motion demo','test_voice')])
            self.assertTrue(r['review']['decoded'])
            m=r['project']['clips'][0]['engineMetadata']
            self.assertEqual(m['templateId'],'virtual-stage-v1')
            self.assertTrue(Path(m['editableProps']['blend']).is_file())
            self.assertAlmostEqual(duration(probe(r['output'])),5.65,delta=.25)
            self.assertEqual(len(r['project']['clips']),2)
            self.assertEqual(r['project']['clips'][1]['engineMetadata']['templateId'],'original-scene-v1')
            self.assertEqual(r['creativeQuality']['reviewed'],1)
            self.assertEqual(r['creativeQuality']['calls'],0)
            self.assertTrue(any(l['kind']=='audio' and l['path']==str(audio) for l in r['project']['layers']))
