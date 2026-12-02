import json
import os
import tempfile
import unittest
from pathlib import Path
from engine import ff, probe
from sfx_engine import (
    ensure_sfx_library, get_sfx_path, register_sound_pack,
    list_sound_packs, browse_sound_library, apply_auto_sound_design,
)
from opus_motion import opus_status, opus_catalog, opus_suggest


class OpusAnd99SoundsTest(unittest.TestCase):
    def test_bundled_99sounds_and_external_sound_pack_registry(self):
        with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as d:
            root = Path(d)
            os.environ['MANARAH_DB'] = str(root / 'sfx_test.sqlite')
            lib = ensure_sfx_library()
            ids = {x['id'] for x in lib}
            self.assertGreaterEqual(len(lib), 28)
            self.assertIn('99s_impact_01', ids)
            self.assertIn('99s_loop_hiphop', ids)
            self.assertTrue(Path(get_sfx_path('99s_impact_01')).is_file())

            # Create a mock external WAV pack with BPM & key metadata
            pack_dir = root / 'Custom99Pack'
            (pack_dir / 'FX').mkdir(parents=True)
            (pack_dir / 'Drum Loops').mkdir(parents=True)
            fx_wav = pack_dir / 'FX' / '99Sounds x Monosounds - Riser C#.wav'
            loop_wav = pack_dir / 'Drum Loops' / '99Sounds x Monosounds - House Loop 124 BPM Am.wav'
            ff(['-f', 'lavfi', '-i', 'sine=frequency=440:duration=0.4', '-ar', '48000', '-ac', '2', str(fx_wav)])
            ff(['-f', 'lavfi', '-i', 'sine=frequency=220:duration=0.6', '-ar', '48000', '-ac', '2', str(loop_wav)])

            reg = register_sound_pack(pack_dir, 'Test 99Sounds Pack')
            self.assertEqual(reg['count'], 2)
            self.assertEqual(len(list_sound_packs()), 1)

            browsed = browse_sound_library(query='124', category='Drum Loops')
            self.assertEqual(browsed['totalMatches'], 1)
            self.assertEqual(browsed['items'][0]['bpm'], 124)

            # Mix bundled 99Sounds FX + bundled 99Sounds Hip-Hop loop onto a real test video
            src_vid = root / 'clip.mp4'
            out_vid = root / 'mixed_99s.mp4'
            ff([
                '-f', 'lavfi', '-i', 'color=c=0x101824:s=320x240:r=30:d=2.0',
                '-f', 'lavfi', '-i', 'anullsrc=r=48000:cl=stereo',
                '-t', '2.0', '-c:v', 'libx264', '-c:a', 'aac', str(src_vid),
            ])
            res = apply_auto_sound_design(
                src_vid,
                events=[
                    {'sfx': '99s_impact_01', 'time': 0.1, 'volume': 0.6},
                    {'sfx': str(fx_wav), 'time': 0.9, 'volume': 0.5},
                ],
                output=out_vid,
                music_bed='99s_loop_hiphop',
                music_volume=0.2,
            )
            self.assertTrue(out_vid.is_file())
            self.assertEqual(res['sfxCount'], 2)
            self.assertTrue(any(s['codec_type'] == 'audio' for s in probe(out_vid)['streams']))

    def test_opus_motion_catalog_and_suggest_contract(self):
        with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as d:
            mock_opus = Path(d) / 'opus-motion-library'
            (mock_opus / 'cli').mkdir(parents=True)
            (mock_opus / 'recipes').mkdir(parents=True)
            (mock_opus / 'cli' / 'mgl.mjs').write_text('// mock cli\n', encoding='utf-8')
            (mock_opus / 'catalog.json').write_text(json.dumps([
                {'id': 'stamp-slam', 'title': 'Stamp Slam', 'category': 'text', 'description': 'Kinetic hook slam', 'durationInFrames': 120, 'takesText': True, 'props': {'keyword': 'REELS'}},
                {'id': 'bar-chart-race', 'title': 'Bar Chart Race', 'category': 'data', 'description': 'Animated data bars', 'durationInFrames': 180, 'takesText': True, 'props': {}},
            ]), encoding='utf-8')
            (mock_opus / 'styles.json').write_text(json.dumps([
                {'id': 'neon-noir', 'name': 'Neon Noir', 'family': 'cinema', 'description': 'High contrast neon'},
            ]), encoding='utf-8')
            (mock_opus / 'transitions.json').write_text(json.dumps({'iris': 20, 'glitch': 15}), encoding='utf-8')
            (mock_opus / 'recipes' / 'hero-aurora-night.json').write_text(json.dumps({'id': 'hero-aurora-night', 'format': 'portrait', 'scenes': [{}]}), encoding='utf-8')

            prev = os.environ.get('MANARAH_OPUS_DIR')
            os.environ['MANARAH_OPUS_DIR'] = str(mock_opus)
            try:
                st = opus_status()
                self.assertTrue(st['installed'])
                self.assertEqual(st['counts']['motions'], 2)
                self.assertEqual(st['counts']['styles'], 1)
                self.assertEqual(st['counts']['transitions'], 2)
                self.assertEqual(st['counts']['recipes'], 1)

                cat = opus_catalog(query='slam', category='text')
                self.assertEqual(cat['totalMatches'], 1)
                self.assertEqual(cat['motions'][0]['id'], 'stamp-slam')

                sug = opus_suggest('kinetic hook slam')
                self.assertGreaterEqual(len(sug['motions']), 1)
                self.assertEqual(sug['motions'][0]['id'], 'stamp-slam')
            finally:
                if prev is None:
                    os.environ.pop('MANARAH_OPUS_DIR', None)
                else:
                    os.environ['MANARAH_OPUS_DIR'] = prev


if __name__ == '__main__':
    unittest.main()
