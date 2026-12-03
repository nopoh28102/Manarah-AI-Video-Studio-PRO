import tempfile,os,unittest
from pathlib import Path
from unittest.mock import patch
from production_journal import Journal,recover,list_runs
from executive_director import plan_idea,execute
class JournalTests(unittest.TestCase):
    def test_dependency_guard(self):
        with tempfile.TemporaryDirectory() as d:
            j=Journal(Path(d),'idea',2,True,False)
            with self.assertRaises(RuntimeError):j.begin('scene:2')
            j.begin('evidence');j.finish('evidence',True)
            j.begin('scene:1');j.finish('scene:1')
            j.begin('scene:2');j.fail(ValueError('private text'))
            self.assertEqual(j.data['status'],'failed')
            self.assertEqual(j.task('scene:2')['errorType'],'ValueError')
            self.assertNotIn('private text',str(j.data))
    def test_recover_after_second_scene_failure(self):
        with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as d,patch.dict(os.environ,{'MANARAH_DB':str(Path(d)/'db.sqlite'),'MANARAH_MOTION_RENDERER':'ffmpeg'}):
            plan=plan_idea('First point\nSecond point','draft')
            plan['scenes'][0].update(route='original-motion',duration=3)
            plan['scenes'][1].update(route='invalid-route',duration=3)
            with self.assertRaises(ValueError):execute(plan,Path(d)/'out.mp4')
            runs=list_runs()
            self.assertEqual(len(runs),1)
            self.assertEqual(runs[0]['status'],'failed')
            self.assertEqual(runs[0]['tasks'][1]['status'],'completed')
            r=recover(runs[0]['runId'])
            self.assertEqual(len(r['project']['clips']),1)
            self.assertTrue(Path(r['project']['subtitles']).is_file())
            self.assertTrue(Path(r['project']['clips'][0]['path']).is_file())
            self.assertFalse((Path(d)/'out.mp4').exists())
            with self.assertRaises(ValueError):recover('../bad')
