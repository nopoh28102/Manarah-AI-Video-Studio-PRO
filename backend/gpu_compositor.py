"""Optional FFmpeg OpenCL static image compositor; real device probe, no downloads.
The default probe requests a GPU. CPU OpenCL is only used by the dedicated CI test.
"""
import math
from pathlib import Path
from engine import run,tool,probe

GPU_DEVICE='opencl=manarah:,device_type=gpu'
def device_args(device=GPU_DEVICE):
    return ['-init_hw_device',device,'-filter_hw_device','manarah']

def graph(main,overlay,out,width,x,y):
    return [f'[{main}]format=yuv420p,hwupload[clmain{out}]',
            f'[{overlay}]scale={width}:-2,format=yuva420p,hwupload[clov{out}]',
            f'[clmain{out}][clov{out}]overlay_opencl=x={x}:y={y},hwdownload,format=yuv420p[{out}]']

def capability(device=GPU_DEVICE):
    try:
        chain=';'.join(graph('0:v:0','1:v:0','v',64,16,16))
        run([tool('ffmpeg'),'-v','error','-nostdin',*device_args(device),
             '-f','lavfi','-i','color=blue:s=160x90:r=8:d=0.25','-f','lavfi','-i','color=red:s=64x32:r=8:d=0.25',
             '-filter_complex',chain,'-map','[v]','-frames:v','2','-f','null','-'],timeout=30)
        return {'available':True,'backend':'opencl','device':'gpu' if device==GPU_DEVICE else 'test-device'}
    except Exception:
        return {'available':False,'backend':'cpu','reason':'No functioning OpenCL device/filter for the selected path'}

def static_geometry(layer,w,h,total):
    """Match CPU overlay semantics only on the supported static subset."""
    def number(key,default):
        v=layer.get(key,default)
        if isinstance(v,bool) or not isinstance(v,(int,float)) or not math.isfinite(v):raise ValueError('Invalid overlay geometry')
        return float(v)
    try:
        path=Path(layer['path'])
        if layer.get('kind') not in ('image','overlay','motion','character') or path.suffix.lower() not in ('.png','.jpg','.jpeg','.webp','.bmp'):return None
        if layer.get('keyframes') or layer.get('chromaKey',{}).get('enabled') or abs(number('rotation',0))>.001 or abs(number('opacity',1)-1)>.001:return None
        x=number('x',.05);y=number('y',.05);fraction=number('width',.35)
        if not 0<=x<=.95 or not 0<=y<=.95 or not .05<=fraction<=1:return None
        if abs(number('end_x',x)-x)>.001 or abs(number('end_y',y)-y)>.001 or abs(number('start',0))>.0001 or number('duration',2)<total-.001:return None
        width=max(2,int(w*fraction)//2*2);left=int(w*x);top=int(h*y)
        info=next(s for s in probe(path)['streams'] if s['codec_type']=='video')
        height=max(2,round(info['height']*width/info['width']/2)*2)
        # Require even, wholly on-screen coordinates for identical YUV chroma behavior.
        if left%2 or top%2 or left+width>w or top+height>h:return None
        return width,left,top
    except (ValueError,TypeError,KeyError,StopIteration,OSError):return None
