import os, sqlite3, tempfile, unittest
from pathlib import Path
from engine import ff, probe, duration
from timeline_bridge import migrate_to_v2, render_v2
from manarah_projects import save_version, list_versions, get_version, detect_missing_media, relink_media
from manarah_mastering import encoder_inventory


class StressAndRecoveryTest(unittest.TestCase):
    def test_1080p_hardware_qsv_and_4k_uhd_export(self):
        with tempfile.TemporaryDirectory() as d:
            p = Path(d)
            src = p / 'src.mp4'
            ff(['-f', 'lavfi', '-i', 'testsrc2=s=640x360:r=30:d=1.5', '-f', 'lavfi', '-i', 'sine=frequency=440:duration=1.5', '-c:v', 'libx264', '-c:a', 'aac', str(src)])

            # 1080p Full HD export
            out_1080 = p / 'export_1080p.mp4'
            r1 = render_v2({'clips': [{'path': str(src), 'start': 0, 'end': 1.2}], 'preset': 'landscape', 'title': 'منارة 1080p'}, out_1080)
            self.assertEqual(r1['width'], 1920)
            self.assertEqual(r1['height'], 1080)

            # Hardware encoder test (uses h264_qsv if available on this Windows Intel GPU!)
            encs = encoder_inventory()
            if encs.get('h264_qsv', {}).get('available'):
                out_qsv = p / 'export_qsv.mp4'
                rq = render_v2({'clips': [{'path': str(src), 'start': 0, 'end': 1.0}], 'preset': 'draft'}, out_qsv, encoder='h264_qsv')
                self.assertEqual(rq['encoder'], 'h264_qsv')
                self.assertTrue(out_qsv.is_file())

            # 4K UHD export (short 0.6s clip to verify real 3840x2160 stream on 2-core laptop)
            out_4k = p / 'export_4k.mp4'
            r4k = render_v2({'clips': [{'path': str(src), 'start': 0, 'end': 0.6}], 'preset': 'uhd'}, out_4k)
            self.assertEqual(r4k['width'], 3840)
            self.assertEqual(r4k['height'], 2160)

    def test_long_project_stress_and_crash_recovery_relink(self):
        with tempfile.TemporaryDirectory() as d:
            p = Path(d)
            src = p / 'base.mp4'
            ff(['-f', 'lavfi', '-i', 'color=c=0x162438:s=320x240:r=30:d=2', '-f', 'lavfi', '-i', 'sine=frequency=330:duration=2', '-c:v', 'libx264', '-c:a', 'aac', str(src)])

            # Stress test: 20 sequential clips + 12 timed layers (long multi-track timeline!)
            clips = [{'path': str(src), 'start': 0.0, 'end': 1.0} for _ in range(20)]
            layers = [{'kind': 'text', 'text': f'فقرة {i+1}', 'start': float(i * 1.5), 'duration': 1.0} for i in range(12)]
            proj = migrate_to_v2({'clips': clips, 'layers': layers, 'preset': 'draft', 'name': 'Stress20'})

            # Versioned SQLite save & crash-recovery simulation
            db_path = p / 'recovery.sqlite'
            conn = sqlite3.connect(db_path)
            try:
                conn.execute('CREATE TABLE IF NOT EXISTS projects (name TEXT PRIMARY KEY, data TEXT NOT NULL, updated REAL NOT NULL)')
                save_version(conn, 'Stress20', proj)
                proj['title'] = 'After Edit'
                save_version(conn, 'Stress20', proj)
                vers = list_versions(conn, 'Stress20')
                self.assertEqual(len(vers), 2)
                restored = get_version(conn, 'Stress20', vers[-1]['id'])
                self.assertEqual(len(restored['clips']), 20)
            finally:
                conn.close()

            # Missing media detection & relinking
            moved = p / 'moved_base.mp4'
            src.rename(moved)
            miss = detect_missing_media(proj)
            self.assertFalse(miss['allPresent'])
            self.assertEqual(len(miss['missing']), 1)
            relinked = relink_media(proj, {str(src): str(moved)})
            self.assertEqual(relinked['replaced'], 20)
            self.assertTrue(detect_missing_media(relinked['project'])['allPresent'])

            # Real render of the 20-clip (20-second) multi-track project
            out_long = p / 'stress_20s.mp4'
            res = render_v2(relinked['project'], out_long)
            self.assertAlmostEqual(res['duration'], 20.0, delta=0.5)


if __name__ == '__main__':
    unittest.main()
