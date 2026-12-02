"""Local, audio-reactive 2D character shots and reference-driven ComfyUI video."""
import math, json, os, re, tempfile, wave, struct, urllib.request, uuid
from pathlib import Path
from engine import ff, probe, duration, PRESETS, tool
from production import new_output, finalize, comfy_generate, local_url

def validate_image(path):
    p=Path(path).resolve(strict=True)
    if p.suffix.lower() not in ('.png','.jpg','.jpeg','.webp','.bmp'):raise ValueError('Choose a still image')
    if p.stat().st_size>30_000_000:raise ValueError('Reference image exceeds 30 MB')
    stream=next((s for s in probe(p)['streams'] if s['codec_type']=='video'),None)
    if not stream:raise ValueError('No image stream')
    return p,stream

def mouth_intervals(wav,threshold=.035,rate=15):
    """RMS gate, not phoneme recognition. Merge short active spans."""
    if not 0<=threshold<=1:raise ValueError('Invalid RMS threshold')
    spans=[]
    with wave.open(str(wav),'rb') as audio:
        if audio.getnchannels()!=1 or audio.getsampwidth()!=2:raise ValueError('Expected mono PCM16')
        hz=audio.getframerate(); block=max(1,round(hz/rate)); pos=0
        while data:=audio.readframes(block):
            samples=struct.unpack('<'+'h'*(len(data)//2),data);length=len(samples)
            rms=math.sqrt(sum(x*x for x in samples)/length)/32768
            a=pos/hz;pos+=length;b=pos/hz
            if rms>=threshold:
                if spans and a-spans[-1][1]<.06:spans[-1]=(spans[-1][0],b)
                else:spans.append((a,b))
    return spans

def animate_character(reference,expression,audio,output,preset='landscape',threshold=.035,progress=lambda x:None):
    """Compose aligned closed/open-mouth reference images with audio-driven expression switches."""
    closed,info=validate_image(reference);opened,other=validate_image(expression)
    if (info['width'],info['height'])!=(other['width'],other['height']):raise ValueError('Both expression images must have exactly the same canvas dimensions and alignment')
    sound=Path(audio).resolve(strict=True);out=new_output(output)
    if preset not in PRESETS:raise ValueError('Invalid format')
    d=duration(probe(sound))
    if not .25<=d<=30:raise ValueError('Audio duration must be 0.25–30 seconds per character shot')
    w,h=PRESETS[preset]
    with tempfile.TemporaryDirectory(dir=out.parent,prefix='character-') as folder:
        p=Path(folder);pcm=p/'gate.wav';temp=p/'shot.mp4'
        progress('Analyzing dialogue amplitude')
        ff(['-i',str(sound),'-vn','-ac','1','-ar','16000','-c:a','pcm_s16le',str(pcm)])
        intervals=mouth_intervals(pcm,float(threshold))
        expr='+'.join(f'between(t\\,{a:.4f}\\,{b:.4f})' for a,b in intervals) or '0'
        fit=f'scale={w}:{h}:force_original_aspect_ratio=decrease:force_divisible_by=2,pad={w}:{h}:(ow-iw)/2:(oh-ih)/2:color=0x172333,setsar=1,fps=30'
        filters=f'[0:v]{fit}[closed];[1:v]{fit}[opened];[closed][opened]overlay=enable={expr}:shortest=1[v]'
        progress('Rendering audio-reactive character')
        ff(['-loop','1','-framerate','30','-i',str(closed),'-loop','1','-framerate','30','-i',str(opened),'-i',str(sound),'-filter_complex',filters,'-map','[v]','-map','2:a:0','-t',str(d),'-c:v','libx264','-pix_fmt','yuv420p','-c:a','aac','-movflags','+faststart',str(temp)])
        return {**finalize(temp,out),'mouth_intervals':len(intervals),'animation':'amplitude-gated two-expression 2D puppet (not phoneme lip sync)'}

def upload_reference(reference,port=8188):
    image,_=validate_image(reference)
    token='manarah-'+uuid.uuid4().hex; filename=token+image.suffix.lower()
    boundary='----'+uuid.uuid4().hex
    body=(f'--{boundary}\r\nContent-Disposition: form-data; name="image"; filename="{filename}"\r\nContent-Type: application/octet-stream\r\n\r\n'.encode()+image.read_bytes()+f'\r\n--{boundary}\r\nContent-Disposition: form-data; name="type"\r\n\r\ninput\r\n--{boundary}--\r\n'.encode())
    req=urllib.request.Request(local_url(port,'/upload/image'),data=body,headers={'Content-Type':'multipart/form-data; boundary='+boundary})
    class NoRedirect(urllib.request.HTTPRedirectHandler):
        def redirect_request(self,*args,**kwargs):return None
    with urllib.request.build_opener(urllib.request.ProxyHandler({}),NoRedirect()).open(req,timeout=60) as response:
        result=json.loads(response.read(1_000_001))
    name=result.get('name',''); sub=result.get('subfolder','')
    if name!=filename or sub not in ('',None) or result.get('type','input')!='input':raise RuntimeError('Unexpected reference upload response')
    return name

def replace_tokens(graph,values):
    seen=set()
    def visit(x):
        if isinstance(x,dict):return {k:visit(v) for k,v in x.items()}
        if isinstance(x,list):return [visit(v) for v in x]
        if isinstance(x,str) and x in values:seen.add(x);return values[x]
        return x
    result=visit(graph)
    if seen!=set(values):raise ValueError('Workflow must contain both exact character reference and prompt placeholders')
    return result

def generate_character(reference,workflow,prompt,output,port=8188,progress=lambda x:None):
    if not 1<=len(prompt.strip())<=2000:raise ValueError('Enter a character action prompt')
    out=new_output(output);graph=json.loads(Path(workflow).read_text(encoding='utf-8'))
    tokens={'__MANARAH_REFERENCE__':'placeholder.png','__MANARAH_PROMPT__':prompt}
    replace_tokens(graph,tokens) # validate before upload
    progress('Uploading reference to your local ComfyUI instance')
    tokens['__MANARAH_REFERENCE__']=upload_reference(reference,port)
    with tempfile.TemporaryDirectory(dir=out.parent) as tmp:
        p=Path(tmp)/'character.json';p.write_text(json.dumps(replace_tokens(graph,tokens),ensure_ascii=False),encoding='utf-8')
        return comfy_generate(p,out,port,progress=progress)
