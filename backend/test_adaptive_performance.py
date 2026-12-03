import unittest,tempfile
from pathlib import Path
from unittest.mock import patch
from adaptive_performance import policy,scope,ffmpeg_args,preflight
class PerformanceTests(unittest.TestCase):
    def test_light_threads_and_explicit_override(self):
        with patch('adaptive_performance.memory',return_value=(8*1024**3,1024**3)),patch('adaptive_performance.os.cpu_count',return_value=8):
            with scope('auto'):
                self.assertEqual(policy()['cpuThreads'],1)
                a=ffmpeg_args(['-i','source.mp4','dest.mp4'])
                self.assertEqual(a.count('-threads'),2)
                self.assertEqual(a[-3:],['-threads','1','dest.mp4'])
                self.assertEqual(ffmpeg_args(['-i','a','-threads','1','b']).count('-threads'),1)
    def test_disk_preflight(self):
        with tempfile.TemporaryDirectory() as d:
            p={'mode':'idea','project':{'preset':'draft'},'scenes':[{'duration':3}]}
            with patch('adaptive_performance.shutil.disk_usage',return_value=type('Disk',(),{'free':1})()):
                with self.assertRaises(RuntimeError):preflight(p,Path(d)/'out.mp4',d)
