import unittest
from unittest.mock import patch
import conversational_director as c

class ConversationalDirectorTests(unittest.TestCase):
    @patch.object(c,'motion_metrics',return_value={'samples':4})
    @patch.object(c,'analyze_reference_style',return_value={'duration':10})
    @patch.object(c,'observe',return_value=[{'time':1.2,'description':'bold title'}])
    def test_reference_consent_and_sampling(self,observe,analyze,motion):
        with self.assertRaises(PermissionError):c.reference('public.mp4',True)
        analyze.assert_not_called()
        local=c.reference('public.mp4')
        self.assertEqual(local['evidenceLevel'],'local-metrics')
        observe.assert_not_called()
        visual=c.reference('public.mp4',True,True)
        self.assertEqual(visual['evidenceLevel'],'sampled-frames')
        self.assertEqual(len(observe.call_args.args[1]),4)
        self.assertTrue(all(0<t<10 for t in observe.call_args.args[1]))
        self.assertFalse(analyze.call_args.kwargs['save'])

    @patch.object(c,'invoke_provider',return_value={'question':'What is the subject?'})
    def test_clarification_consent_and_validation(self,invoke):
        with self.assertRaises(PermissionError):c.clarify('Make a reel','codex','idea')
        invoke.assert_not_called()
        self.assertEqual(c.clarify('Make a reel','codex','idea',True)['question'],'What is the subject?')
        self.assertEqual(invoke.call_args.kwargs['retries'],0)
        invoke.return_value={'question':'x'*351}
        with self.assertRaises(ValueError):c.clarify('Make a reel','codex','idea',True)

    @patch.object(c,'tool',return_value='ffmpeg')
    @patch.object(c,'run',return_value=('', 'lavfi.signalstats.YDIF=0\nlavfi.signalstats.YDIF=5\nlavfi.signalstats.YDIF=15'))
    def test_temporal_evidence(self,run,tool):
        result=c.motion_metrics('reference.mp4',20)
        self.assertEqual(result['windows'],4)
        self.assertEqual(result['samples'],8)
        self.assertEqual(result['meanLumaDifference'],10)
        self.assertEqual(result['highChangeFraction'],.5)

    def test_brightness_ramp_candidates(self):
        self.assertEqual(c.fade_candidates([10,20,35,45,45,35,20,10]),2)
        self.assertEqual(c.fade_candidates([10,90,12,85]),0)

    def test_variant_selection(self):
        a={'preset':'draft','duration':4,'elements':[]}
        with patch('creative_quality.validate',side_effect=lambda s:s),patch('creative_quality.check_media') as check,patch('creative_quality.lint',side_effect=[[{'code':'x'}],[]]):
            result=c.compare_variants('a.mp4','b.mp4',a,a)
            self.assertEqual(result['choice'],'after')
            self.assertEqual(check.call_count,2)
        with self.assertRaises(PermissionError):
            c.compare_variants('a.mp4','b.mp4',a,a,visual=True)
        with patch('creative_quality.validate',side_effect=lambda s:s):
            with self.assertRaises(ValueError):
                c.compare_variants('a.mp4','b.mp4',a,{**a,'duration':5})

if __name__=='__main__':unittest.main()
