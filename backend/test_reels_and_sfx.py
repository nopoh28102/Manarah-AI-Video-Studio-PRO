import tempfile, unittest
from pathlib import Path
from engine import ff, probe
from sfx_engine import ensure_sfx_library, apply_auto_sound_design
from reels_engine import (
    VIRAL_REELS_TEMPLATES, VIRAL_TRANSITIONS, VIRAL_CAPTION_STYLES,
    build_viral_reels_html, build_viral_captions_ass, assemble_viral_reel,
)


class ViralReelsAndSfxTest(unittest.TestCase):
    def test_12_sfx_library_and_gsap_html_scenes(self):
        rows = ensure_sfx_library()
        self.assertGreaterEqual(len(rows), 28)
        for r in rows:
            p = Path(r['path'])
            self.assertTrue(p.is_file())
            self.assertGreater(p.stat().st_size, 4000)

        self.assertGreaterEqual(len(VIRAL_REELS_TEMPLATES), 6)
        self.assertGreaterEqual(len(VIRAL_TRANSITIONS), 8)
        self.assertGreaterEqual(len(VIRAL_CAPTION_STYLES), 4)

        html = build_viral_reels_html('reels-big-stat', {'title': 'تقدم النطق', 'metric': '89%'}, 1080, 1920, 4.0)
        self.assertIn('window.__MANARAH_SEEK__', html)
        self.assertIn('CairoPro', html)
        self.assertIn('ring-fg', html)

        ass = build_viral_captions_ass([{'start': 0.0, 'end': 3.0, 'text': 'انزل لمستوى نظره وتكلم ببطء'}], 1080, 1920, 'hormozi-gold')
        self.assertIn('Style: ViralCap,Cairo', ass)
        self.assertIn('\\fscx114', ass)

    def test_viral_reel_assembly_transitions_rgb_glitch_auto_sfx_and_word_captions(self):
        with tempfile.TemporaryDirectory() as d:
            p = Path(d)
            s1 = p / 's1.mp4'
            s2 = p / 's2.mp4'
            s3 = p / 's3.mp4'
            ff(['-f', 'lavfi', '-i', 'color=c=0x0a1628:s=360x640:r=30:d=2.2', '-c:v', 'libx264', str(s1)])
            ff(['-f', 'lavfi', '-i', 'color=c=0x162838:s=360x640:r=30:d=2.2', '-c:v', 'libx264', str(s2)])
            ff(['-f', 'lavfi', '-i', 'color=c=0x112420:s=360x640:r=30:d=2.2', '-c:v', 'libx264', str(s3)])

            out = p / 'viral_reel.mp4'
            res = assemble_viral_reel(
                [str(s1), str(s2), str(s3)],
                out,
                captions=[
                    {'start': 0.2, 'end': 2.0, 'text': '٣ أخطاء تؤخر النطق'},
                    {'start': 2.3, 'end': 4.8, 'text': 'تكلم ببطء وانتظر الاستجابة'},
                ],
                caption_style='hormozi-gold',
                transitions=['zoom_punch', 'rgb_glitch'],
                music_bed='ambient_reels_beat',
                auto_sfx=True,
                width=360,
                height=640,
                fps=30,
            )
            self.assertTrue(out.is_file())
            self.assertTrue(res['review']['decoded'])
            self.assertGreaterEqual(res['sfxEvents'], 6)
            self.assertEqual(res['width'], 360)
            self.assertEqual(res['height'], 640)
            self.assertTrue(any(s['codec_type'] == 'audio' for s in probe(out)['streams']))


if __name__ == '__main__':
    unittest.main()
