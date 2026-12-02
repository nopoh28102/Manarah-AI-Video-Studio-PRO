import tempfile, unittest
from pathlib import Path
from engine import probe
from motion_studio import (
    list_templates, sanitize_scene_security,
    hyperframes_create_project, hyperframes_list_projects,
    hyperframes_update_project, hyperframes_render_project,
    hyperframes_ai_generate, remotion_inspect,
)


class MotionStudioTest(unittest.TestCase):
    def test_17_templates_and_sandbox_security(self):
        tpls = list_templates()
        self.assertGreaterEqual(len(tpls), 16)
        ids = {t['id'] for t in tpls}
        self.assertIn('speech-therapy-articulation', ids)
        self.assertIn('aba-visual-schedule', ids)
        self.assertIn('animated-statistics', ids)
        self.assertIn('lower-third', ids)
        with self.assertRaises(ValueError):
            sanitize_scene_security('<script>require("fs")</script>')
        with self.assertRaises(ValueError):
            sanitize_scene_security('<script>window.studio.run("render")</script>')
        with self.assertRaises(ValueError):
            sanitize_scene_security('<script>fetch("https://evil.test")</script>')

    def test_hyperframes_project_versioning_ai_and_real_mp4_render(self):
        with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as d:
            ws = Path(d) / 'ws'
            created = hyperframes_create_project(
                'شرح النطق',
                'speech-therapy-articulation',
                {'title': 'تَدْرِيبُ حَرْفِ الرَّاءِ', 'items': ['رَ — رُمَّان', 'رُ — رُمُوش']},
                duration_sec=3.0,
                preset='draft',
                workspace=ws,
            )
            self.assertIn('window.__MANARAH_SEEK__', created['html'])
            self.assertEqual(len(hyperframes_list_projects(ws)), 1)

            updated = hyperframes_update_project(created['folder'], props={'badge': 'النسخة 2'})
            self.assertEqual(updated['meta']['version'], 2)

            out_mp4 = Path(d) / 'speech_motion.mp4'
            res = hyperframes_render_project(created['folder'], out_mp4)
            self.assertTrue(out_mp4.is_file())
            self.assertAlmostEqual(res['duration'], 3.0, delta=0.3)
            self.assertEqual(res['engineMetadata']['engine'], 'hyperframes')
            self.assertEqual(probe(out_mp4)['streams'][0]['width'], 640)

            # AI generation with mocked provider returning structured JSON
            def mock_ask(provider, prompt, model):
                return {
                    'name': 'إحصاءات منارة',
                    'templateId': 'animated-statistics',
                    'duration': 3.0,
                    'props': {'title': 'تطور المهارات', 'items': ['النطق: 88%', 'الفهم: 94%'], 'rtl': True},
                }

            ai_proj = hyperframes_ai_generate('اصنع موشن إحصائي لتطور النطق', provider='codex', preset='draft', workspace=ws, ask=mock_ask)
            out_stats = Path(d) / 'stats_motion.mp4'
            res2 = hyperframes_render_project(ai_proj['folder'], out_stats)
            self.assertTrue(out_stats.is_file())
            self.assertAlmostEqual(res2['duration'], 3.0, delta=0.3)

    def test_remotion_composition_discovery(self):
        with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as d:
            root = Path(d)
            (root / 'src').mkdir()
            (root / 'src' / 'index.tsx').write_text(
                '<Composition id="ArabicExplainer" durationInFrames={150} fps={30} width={1920} height={1080} />',
                encoding='utf-8',
            )
            info = remotion_inspect(root)
            self.assertEqual(len(info['compositions']), 1)
            self.assertEqual(info['compositions'][0]['id'], 'ArabicExplainer')
            self.assertIn('Remotion Company License', info['licenseNotice'])


if __name__ == '__main__':
    unittest.main()
