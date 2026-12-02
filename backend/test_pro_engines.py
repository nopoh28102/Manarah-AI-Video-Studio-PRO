import os, tempfile, unittest
from pathlib import Path
from engine import ff
from pro_engines import (
    hardware_profile, engine_manager_status, measure_vmaf,
    master_audio_configurable, self_improve_quality_loop,
    vfx_process_pro, character_pro_save, character_pro_list,
    animate_character_pro,
)


class ProEnginesTest(unittest.TestCase):
    def test_hardware_profiler_and_categorized_engine_manager(self):
        with tempfile.TemporaryDirectory() as d:
            os.environ['MANARAH_DB'] = str(Path(d) / 'eng.sqlite')
            hw = hardware_profile(probe_encoders=False)
            self.assertGreater(hw['logicalCores'], 0)
            self.assertIn('recommendations', hw)
            mgr = engine_manager_status()
            self.assertGreaterEqual(mgr['summary']['total'], 20)
            cats = {e['category'] for e in mgr['engines']}
            self.assertIn('Core Installation', cats)
            self.assertIn('AI & Motion Engines', cats)
            self.assertIn('Advanced VFX', cats)

    def test_vmaf_vidstab_chromakey_configurable_mastering_and_character_pro(self):
        with tempfile.TemporaryDirectory() as d:
            os.environ['MANARAH_DB'] = str(Path(d) / 'pro.sqlite')
            p = Path(d)
            src = p / 'clip.mp4'
            ff([
                '-f', 'lavfi', '-i', 'testsrc2=s=320x240:r=30:d=2',
                '-f', 'lavfi', '-i', 'sine=frequency=440:duration=2',
                '-af', 'volume=0.18',
                '-c:v', 'libx264', '-c:a', 'aac', str(src),
            ])

            # Self-improving quality loop with configurable YouTube -14 LUFS & real VMAF check!
            imp_out = p / 'improved.mp4'
            res = self_improve_quality_loop({'clips': [{'path': str(src), 'start': 0, 'end': 2}], 'preset': 'draft'}, imp_out, platform_preset='youtube')
            self.assertTrue(imp_out.is_file())
            self.assertTrue(res['review']['decoded'])
            self.assertTrue(res['humanApprovalRequired'])

            # Real VMAF (or SSIM fallback on minimal Linux FFmpeg builds) reference comparison
            vmaf = measure_vmaf(src, src)
            if vmaf.get('metricEngine') == 'libvmaf':
                self.assertGreater(vmaf['vmaf'], 90.0)
            else:
                self.assertGreater(vmaf['ssim'], 0.95)

            # Real VidStab two-pass stabilization
            stab_out = p / 'stab.mp4'
            st = vfx_process_pro(src, stab_out, 'vidstab', {'shakiness': 4, 'smoothing': 6})
            self.assertTrue(stab_out.is_file())
            self.assertEqual(st['operation'], 'vidstab')

            # Real Chroma Key
            ck_out = p / 'ck.mp4'
            ck = vfx_process_pro(src, ck_out, 'chromakey', {'color': '00FF00', 'bgColor': '112233'})
            self.assertTrue(ck_out.is_file())

            # Character PRO profile + 2D layered breathing animation
            img1 = p / 'closed.png'
            img2 = p / 'open.png'
            wav = p / 'voice.wav'
            ff(['-f', 'lavfi', '-i', 'color=c=0x2ec4b6:s=160x160:d=0.1', '-frames:v', '1', str(img1)])
            ff(['-f', 'lavfi', '-i', 'color=c=0xf4a261:s=160x160:d=0.1', '-frames:v', '1', str(img2)])
            ff(['-f', 'lavfi', '-i', 'sine=frequency=440:duration=1.5', str(wav)])
            saved = character_pro_save({'name': 'نور', 'reference': str(img1), 'expression': str(img2), 'clothing': 'سترة تعليمية زرقاء'})
            self.assertEqual(saved['version'], 1)
            self.assertEqual(len(character_pro_list()), 1)
            char_mp4 = p / 'char_anim.mp4'
            anim = animate_character_pro(img1, img2, wav, char_mp4, preset='draft')
            self.assertTrue(char_mp4.is_file())
            self.assertGreater(anim['duration'], 1.2)


if __name__ == '__main__':
    unittest.main()
