import os,tempfile,unittest
from pathlib import Path
from unittest.mock import patch
from engine import ff,probe
from timeline_bridge import render_v2
from gpu_compositor import capability,static_geometry,device_args,graph
class CompositorTests(unittest.TestCase):
    def test_cpu_fallback_and_source_integrity(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d);src=p/'src.mp4';logo=p/'logo.png'
            ff(['-f','lavfi','-i','color=blue:s=320x180:r=30:d=2','-c:v','libx264',str(src)])
            ff(['-f','lavfi','-i','color=red:s=64x32','-frames:v','1','-threads','1',str(logo)])
            original=src.read_bytes()
            project={'preset':'draft','gpuCompositingEnabled':True,'clips':[{'path':str(src),'start':0,'end':2}],'layers':[{'path':str(logo),'kind':'image','start':0,'duration':2,'x':0,'y':0,'width':.25}]}
            with patch('gpu_compositor.capability',return_value={'available':False}):
                r=render_v2(project,p/'cpu.mp4')
            self.assertEqual(r['gpuCompositor']['status'],'unavailable')
            self.assertEqual(src.read_bytes(),original)
            self.assertTrue((p/'cpu.mp4').is_file())
    def test_actual_opencl_filter_on_ci_device(self):
        if os.environ.get('MANARAH_OPENCL_TEST')!='1':self.skipTest('Dedicated OpenCL CPU reference runtime')
        device='opencl=manarah:0.0'
        self.assertTrue(capability(device)['available'])
        with tempfile.TemporaryDirectory() as d:
            p=Path(d);src=p/'src.mp4';logo=p/'logo.png'
            ff(['-f','lavfi','-i','color=blue:s=320x180:r=30:d=2','-c:v','libx264',str(src)])
            ff(['-f','lavfi','-i','color=red:s=64x32','-frames:v','1','-threads','1',str(logo)])
            project={'preset':'draft','gpuCompositingEnabled':True,'clips':[{'path':str(src),'start':0,'end':2}],'layers':[{'path':str(logo),'kind':'image','start':0,'duration':2,'x':0,'y':0,'width':.25}]}
            with patch('gpu_compositor.capability',return_value={'available':True}),patch('gpu_compositor.device_args',return_value=device_args(device)):
                r=render_v2(project,p/'cl.mp4')
            self.assertEqual(r['gpuCompositor']['status'],'opencl')
            self.assertAlmostEqual(r['duration'],2,delta=.2)
            self.assertTrue(any(s['codec_type']=='video' for s in probe(r['output'])['streams']))
