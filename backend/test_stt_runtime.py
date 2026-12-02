import unittest,tempfile,os
from pathlib import Path
from unittest.mock import patch
from manarah_stt import status,python_path,isolated_transcribe
class SpeechRuntimeTest(unittest.TestCase):
    def test_missing_runtime_does_not_download(self):
        with tempfile.TemporaryDirectory() as d:
            with patch.dict(os.environ,{'MANARAH_DB':str(Path(d)/'test.sqlite')}):
                self.assertFalse(status()['ready'])
                self.assertTrue(str(python_path()).startswith(d))
                with self.assertRaises(RuntimeError):isolated_transcribe('not-read.mp4','out.srt')
if __name__=='__main__':unittest.main()
