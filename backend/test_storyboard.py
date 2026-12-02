import tempfile,unittest
from pathlib import Path
from storyboard import produce,graph_with_prompt,validate_story
class StoryTest(unittest.TestCase):
    def test_actual_script_to_mp4(self):
        with tempfile.TemporaryDirectory() as d:
            path=Path(d)/'story.mp4'
            story=[{'title':'منارة','seconds':2},{'title':'تعلم','seconds':2}]
            result=produce(story,path,'draft')
            self.assertTrue(path.exists());self.assertEqual(result['scene_count'],2);self.assertAlmostEqual(result['duration'],4,delta=.3)
            self.assertTrue(result['review']['decoded'])
    def test_graph_and_limits(self):
        graph={'1':{'inputs':{'text':'__MANARAH_PROMPT__'}}}
        self.assertEqual(graph_with_prompt(graph,'new')['1']['inputs']['text'],'new')
        self.assertEqual(graph['1']['inputs']['text'],'__MANARAH_PROMPT__')
        with self.assertRaises(ValueError):graph_with_prompt({},'new')
        with self.assertRaises(ValueError):validate_story([{'title':'x','seconds':100}])
if __name__=='__main__':unittest.main()
