"""Optional CPU-only U2NETP foreground masks. User provides official model and Python.
Fixed preprocessing, no model download, no arbitrary generated code or network."""
import hashlib,json,os,re,subprocess,uuid,math
from pathlib import Path
from engine import ff,probe,duration
from motion_studio import motion_workspace_root
from production import finalize
from light_tracking import bounded

# Known upstream U2NETP release checksum; used to prevent running other arbitrary models.
CHECKSUM='8e83ca70e441ab06c318d82300c84806'
INFER=r'''
import sys,json
from pathlib import Path
import numpy as np
import onnxruntime as ort
from PIL import Image
d=json.load(sys.stdin)
opts=ort.SessionOptions()
opts.intra_op_num_threads=2
opts.inter_op_num_threads=1
s=ort.InferenceSession(d["model"],sess_options=opts,providers=["CPUExecutionProvider"])
inputs=s.get_inputs()
if len(inputs)!=1:raise ValueError("Expected U2NETP image model")
mean=np.array([.485,.456,.406],dtype=np.float32)
std=np.array([.229,.224,.225],dtype=np.float32)
previous=None
for f in sorted(Path(d["frames"]).glob("frame-*.png")):
    im=Image.open(f).convert("RGB")
    x=np.asarray(im.resize((320,320),Image.Resampling.LANCZOS),dtype=np.float32)
    x=(x/max(float(x.max()),1e-6)-mean)/std
    pred=np.asarray(s.run(None,{inputs[0].name:np.expand_dims(x.transpose(2,0,1),0)})[0])[0,0]
    if pred.shape!=(320,320) or not np.isfinite(pred).all():raise ValueError("Invalid matte")
    span=float(pred.max()-pred.min())
    if span<1e-6:raise ValueError("No discernible foreground")
    pred=(pred-pred.min())/span
    if previous is not None:pred=.8*pred+.2*previous
    previous=pred
    mask=Image.fromarray(np.uint8(np.clip(pred,0,1)*255),mode="L").resize(im.size,Image.Resampling.BILINEAR)
    mask.save(Path(d["masks"])/f.name)
print("ok")
'''

def model_check(model_path):
    p=Path(model_path).resolve(strict=True)
    if p.suffix.lower()!='.onnx' or not 1_000_000<p.stat().st_size<10_000_000:raise ValueError('Select official small U2NETP ONNX model')
    if hashlib.md5(p.read_bytes(),usedforsecurity=False).hexdigest()!=CHECKSUM:raise ValueError('Model checksum does not match the upstream U2NETP release')
    return p

def composite(stage,seconds,bg):
    # Result is intentionally a baked foreground-on-color video. Matte is also retained separately.
    src=stage/'frames'/'frame-%05d.png';masks=stage/'masks'/'frame-%05d.png'
    frame=next((stage/'frames').glob('frame-*.png'))
    stream=next(x for x in probe(frame)['streams'] if x['codec_type']=='video')
    w,h=stream['width'],stream['height']
    out=stage/'candidate.mp4';maskvideo=stage/'matte.mp4';final=stage/'isolated.mp4'
    ff(['-framerate','8','-i',str(src),'-framerate','8','-i',str(masks),'-f','lavfi','-i',f'color=c=0x{bg[1:]}:s={w}x{h}:r=8:d={seconds}',
        '-filter_complex','[0:v]format=rgba[fg];[1:v]format=gray[m];[fg][m]alphamerge[alpha];[2:v][alpha]overlay=shortest=1,fps=30,format=yuv420p[v]',
        '-map','[v]','-an','-t',str(seconds),'-c:v','libx264',str(out)])
    ff(['-framerate','8','-i',str(masks),'-vf','fps=30,format=yuv420p','-an','-t',str(seconds),'-c:v','libx264',str(maskvideo)])
    r=finalize(out,final);out.unlink()
    return {**r,'matte':str(maskvideo),'renderer':'u2netp-cpu','reviewRequired':True,'sampleFps':8}

def isolate(source,start,end,executable,model_path,bg='#102235',progress=lambda s:None):
    src=Path(source).resolve(strict=True)
    exe=Path(executable).resolve(strict=True);model=model_check(model_path)
    if not exe.is_file() or not re.fullmatch(r'#[0-9A-Fa-f]{6}',bg):raise ValueError('Invalid Python executable or background color')
    total=duration(probe(src));start=bounded(start,0,total);end=bounded(end,start,total);seconds=end-start
    if not .5<=seconds<=5:raise ValueError('Low-memory matte supports 0.5–5 second shots')
    stage=motion_workspace_root()/('matte-'+uuid.uuid4().hex)
    frames=stage/'frames';masks=stage/'masks';frames.mkdir(parents=True);masks.mkdir()
    progress('Extract at most 40 frames for small-model inference')
    ff(['-ss',str(start),'-i',str(src),'-t',str(seconds),'-an','-vf','fps=8,scale=640:640:force_original_aspect_ratio=decrease:force_divisible_by=2','-frames:v','40',str(frames/'frame-%05d.png')])
    env={k:v for k,v in os.environ.items() if not any(token in k.upper() for token in ('API_KEY','AUTH_TOKEN','PASSWORD','SECRET'))}
    progress('CPU neural foreground inference (optional installed model)')
    p=subprocess.run([str(exe),'-I','-c',INFER],cwd=stage,input=json.dumps({'model':str(model),'frames':str(frames),'masks':str(masks)}),encoding='utf-8',errors='replace',capture_output=True,timeout=600,env=env)
    names={x.name for x in frames.glob('frame-*.png')}
    if p.returncode or not names or names!={x.name for x in masks.glob('frame-*.png')}:raise RuntimeError('U2NETP inference failed; install numpy, pillow and onnxruntime in selected Python. No automatic download.')
    progress('Composite foreground and retain grayscale matte')
    return composite(stage,seconds,bg)
