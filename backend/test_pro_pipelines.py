import os, tempfile, unittest
from pathlib import Path
from engine import ff, probe
from orchestrator import (
    AGENT_ROLES_12, provider_capabilities, run_12_agent_studio,
    list_agent_sessions, one_prompt_produce,
)
from intelligence_pro import (
    brand_kit_list, brand_kit_save, semantic_analyze_pro,
    analyze_reference_style, list_style_profiles, export_short_pro,
)


class ProPipelinesTest(unittest.TestCase):
    def test_12_agent_studio_and_one_prompt_end_to_end_real_mp4(self):
        with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as d:
            os.environ['MANARAH_DB'] = str(Path(d) / 'test.sqlite')
            self.assertEqual(len(AGENT_ROLES_12), 12)
            caps = provider_capabilities()
            self.assertTrue(caps['noSilentPaidFallback'])

            session = run_12_agent_studio(
                'فيديو تعليمي قصير عن تنمية النطق عند الأطفال',
                provider='local-deterministic',
            )
            self.assertEqual(len(session['decisions']), 12)
            self.assertEqual(len(list_agent_sessions()), 1)

            bp = session['blueprint']
            bp['preset'] = 'draft'
            for s in bp['scenes']:
                s['seconds'] = 2.5

            out_mp4 = Path(d) / 'one_prompt_final.mp4'
            kit = brand_kit_save({'name': 'منارة اختبار', 'primaryColor': '#2EC4B6'})
            result = one_prompt_produce(bp, out_mp4, preset='draft', brand_kit=kit)
            self.assertTrue(out_mp4.is_file())
            self.assertTrue(result['review']['decoded'])
            self.assertGreater(result['duration'], 7.0)
            self.assertEqual(len(result['scenes']), 4)
            self.assertTrue(Path(result['subtitles']).is_file())

    def test_semantic_therapy_guard_style_profile_brand_kit_and_shorts_pro(self):
        with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as d:
            os.environ['MANARAH_DB'] = str(Path(d) / 'intel.sqlite')
            src = Path(d) / 'session.mp4'
            srt = Path(d) / 'session.srt'
            # 1s tone + 2s therapeutic wait pause + 1s tone
            ff([
                '-f', 'lavfi', '-i', 'testsrc2=s=320x240:r=30:d=4',
                '-f', 'lavfi', '-i', 'aevalsrc=if(between(t\\,1.0\\,3.0)\\,0\\,0.3*sin(2*PI*440*t)):s=48000:d=4',
                '-c:v', 'libx264', '-c:a', 'aac', str(src),
            ])
            srt.write_text('1\n00:00:00,000 --> 00:00:01,500\nمرحباً يا بطل\n\n2\n00:00:02,000 --> 00:00:03,800\nقل كلمة سمكة بوضوح\n', encoding='utf-8')

            # Therapy safety guard protects the 2.0s pause instead of cutting it!
            sem = semantic_analyze_pro({'clips': [{'path': str(src), 'start': 0, 'end': 4}]}, therapy_safe=True)
            self.assertTrue(sem['therapySafeGuard'])
            self.assertGreaterEqual(len(sem['editingPlan']['protectedTherapeuticSpans']), 1)
            self.assertEqual(len(sem['editingPlan']['cutSuggestions']), 0)

            # Reference style profile saved to SQLite
            prof = analyze_reference_style(src, name='أسلوب منارة', save=True)
            self.assertEqual(prof['name'], 'أسلوب منارة')
            self.assertEqual(len(list_style_profiles()), 1)

            # Brand kit default & persistence
            kits = brand_kit_list()
            self.assertTrue(any(k['id'] == 'manarah-official' for k in kits))

            # Shorts v2 with Arabic animated captions
            short_mp4 = Path(d) / 'short_9x16.mp4'
            sh = export_short_pro(src, srt, 0.0, 3.8, short_mp4, preset='portrait', brand_title='منارة')
            self.assertTrue(short_mp4.is_file())
            self.assertEqual(sh['width'], 1080)
            self.assertEqual(sh['height'], 1920)
            self.assertEqual(sh['captionCount'], 2)


if __name__ == '__main__':
    unittest.main()
