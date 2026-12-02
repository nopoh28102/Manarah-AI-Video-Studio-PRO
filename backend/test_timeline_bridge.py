import tempfile, unittest
from pathlib import Path
from engine import ff, probe, duration
from timeline_bridge import (
    migrate_to_v2, interpolate_keyframes, cubic_bezier,
    render_v2, extract_waveform, extract_thumbnails, generate_proxy,
    export_otio, import_otio, timeline_total_duration,
)


class TimelineBridgeTest(unittest.TestCase):
    def test_bezier_and_keyframe_interpolation(self):
        self.assertAlmostEqual(cubic_bezier(0.0, 0.42, 0.0, 0.58, 1.0), 0.0, places=4)
        self.assertAlmostEqual(cubic_bezier(1.0, 0.42, 0.0, 0.58, 1.0), 1.0, places=4)
        mid = cubic_bezier(0.5, 0.42, 0.0, 0.58, 1.0)
        self.assertAlmostEqual(mid, 0.5, delta=0.05)
        kfs = [
            {'property': 'x', 'time': 0.0, 'value': 0.1, 'easing': 'ease-in-out'},
            {'property': 'x', 'time': 2.0, 'value': 0.9, 'easing': 'linear'},
        ]
        self.assertAlmostEqual(interpolate_keyframes(kfs, 'x', 0.0, 0.0), 0.1, places=4)
        self.assertAlmostEqual(interpolate_keyframes(kfs, 'x', 1.0, 0.0), 0.5, delta=0.05)
        self.assertAlmostEqual(interpolate_keyframes(kfs, 'x', 2.0, 0.0), 0.9, places=4)

    def test_v2_real_render_transitions_speed_text_waveform_thumbs_proxy_and_otio(self):
        with tempfile.TemporaryDirectory() as d:
            p = Path(d)
            c1 = p / 'clip1.mp4'
            c2 = p / 'clip2.mp4'
            bed = p / 'bed.wav'
            badge = p / 'badge.png'
            ff(['-f', 'lavfi', '-i', 'testsrc2=s=320x240:r=30:d=2', '-f', 'lavfi', '-i', 'sine=frequency=440:duration=2', '-c:v', 'libx264', '-c:a', 'aac', str(c1)])
            ff(['-f', 'lavfi', '-i', 'color=c=0x1e3a5f:s=320x240:r=30:d=2', '-f', 'lavfi', '-i', 'sine=frequency=330:duration=2', '-c:v', 'libx264', '-c:a', 'aac', str(c2)])
            ff(['-f', 'lavfi', '-i', 'sine=frequency=220:duration=3', str(bed)])
            ff(['-f', 'lavfi', '-i', 'color=c=0x00ff00:s=120x80:d=0.1', '-frames:v', '1', str(badge)])

            # Real waveform, thumbnails & proxy
            wf = extract_waveform(c1, bins=40)
            self.assertTrue(wf['has_audio'])
            self.assertEqual(len(wf['peaks']), 40)
            self.assertGreater(max(wf['peaks']), 0.08)

            thumbs = extract_thumbnails(c1, count=3, width=96)
            self.assertEqual(len(thumbs['thumbnails']), 3)
            self.assertTrue(thumbs['thumbnails'][0]['dataUrl'].startswith('data:image/jpeg;base64,'))

            proxy_out = p / 'proxy.mp4'
            pr = generate_proxy(c1, proxy_out, height=240)
            self.assertTrue(proxy_out.is_file())
            self.assertGreater(pr['duration'], 1.5)

            # Full v2 project with transitions, speed, color grade, Arabic text layer, keyframed overlay & audio ducking
            proj = migrate_to_v2({
                'name': 'مشروع منارة التجريبي',
                'preset': 'draft',
                'clips': [
                    {'path': str(c1), 'start': 0.0, 'end': 1.5, 'speed': 1.0, 'fadeIn': 0.2},
                    {'path': str(c2), 'start': 0.0, 'end': 1.5, 'speed': 1.5, 'transitionIn': {'type': 'dissolve', 'duration': 0.4}},
                ],
                'layers': [
                    {'kind': 'image', 'path': str(badge), 'start': 0.2, 'duration': 1.2, 'x': 0.1, 'y': 0.1, 'end_x': 0.5, 'end_y': 0.2, 'width': 0.25, 'opacity': 0.85},
                    {'kind': 'text', 'text': 'منارة للتعليم وتطوير النطق', 'start': 0.1, 'duration': 1.5, 'x': 0.5, 'y': 0.8, 'fontSize': 28, 'color': '#FFFFFF', 'bgColor': '#13263A', 'animation': 'slide-up'},
                ],
                'music': str(bed),
                'music_volume': 0.18,
                'colorGrade': {'enabled': True, 'contrast': 1.08, 'saturation': 1.12, 'temperature': 0.08, 'vignette': 0.2},
                'audioMaster': {'platformPreset': 'youtube', 'targetLufs': -14.0, 'truePeak': -1.0, 'ducking': True, 'deEsser': True},
            })
            self.assertEqual(proj['schemaVersion'], 2)
            self.assertGreater(timeline_total_duration(proj), 1.8)

            # OTIO export & lossless Manarah roundtrip
            otio_path = p / 'timeline.otio'
            exp = export_otio(proj, otio_path)
            self.assertEqual(exp['clipCount'], 2)
            imp = import_otio(otio_path)
            self.assertTrue(imp['nativeManarah'])
            self.assertEqual(len(imp['project']['clips']), 2)
            self.assertEqual(imp['project']['audioMaster']['targetLufs'], -14.0)

            # Real v2 render
            out_mp4 = p / 'v2_out.mp4'
            res = render_v2(proj, out_mp4)
            self.assertTrue(out_mp4.is_file())
            self.assertEqual(res['width'], 640)
            self.assertEqual(res['height'], 360)
            self.assertAlmostEqual(res['duration'], 2.1, delta=0.35)
            self.assertEqual(len(probe(out_mp4)['streams']), 2)


if __name__ == '__main__':
    unittest.main()
