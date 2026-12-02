"""Independent timed overlay/audio layers over a non-destructive base edit."""
import math, os, tempfile
from pathlib import Path
from engine import render, validate, probe, duration, ff, PRESETS
from production import new_output, finalize

def number(value,low,high):
    v=float(value)
    if not math.isfinite(v) or not low<=v<=high: raise ValueError('Layer value outside allowed range')
    return v

def layers(project,total):
    values=project.get('layers',[])
    if not isinstance(values,list) or len(values)>32: raise ValueError('Maximum 32 layers')
    result=[]
    for layer in values:
        p=Path(layer['path']).resolve(strict=True); kind=layer['kind']
        start=number(layer['start'],0,total-.1); length=number(layer['duration'],.1,total-start+.001)
        if kind=='overlay':
            image=p.suffix.lower() in ('.png','.jpg','.jpeg','.webp','.bmp')
            info=probe(p)
            if not any(s['codec_type']=='video' for s in info['streams']): raise ValueError('Overlay requires visual media')
            if not image and length>duration(info)+.02: raise ValueError('Overlay exceeds source duration')
            result.append(dict(path=p,kind=kind,start=start,duration=length,image=image,x=number(layer.get('x',.05),0,.95),y=number(layer.get('y',.05),0,.95),width=number(layer.get('width',.30),.05,1),end_x=number(layer.get('end_x',layer.get('x',.05)),0,.95),end_y=number(layer.get('end_y',layer.get('y',.05)),0,.95)))
        elif kind=='audio':
            info=probe(p)
            if not any(s['codec_type']=='audio' for s in info['streams']): raise ValueError('Audio layer has no audio')
            if length>duration(info)+.02: raise ValueError('Audio layer exceeds source duration')
            result.append(dict(path=p,kind=kind,start=start,duration=length,volume=number(layer.get('volume',.5),0,2)))
        else: raise ValueError('Unknown layer kind')
    return result

def export_multitrack(project,output,progress=lambda x:None):
    out=new_output(output); clips=validate(project); total=sum(b-a for _,a,b,_ in clips)
    tracks=layers(project,total); w,h=PRESETS[project.get('preset','landscape')]
    with tempfile.TemporaryDirectory(dir=out.parent) as d:
        folder=Path(d); base=folder/'base.mp4'; result=render(project,base,progress)
        if not tracks: return finalize(base,out)
        args=['-i',str(base)]; filters=[]; v='0:v:0'; aud=['0:a:0']
        for i,l in enumerate(tracks,1):
            if l['kind']=='overlay' and l['image']: args+=['-loop','1','-framerate','30','-t',str(l['duration']),'-i',str(l['path'])]
            else: args+=['-i',str(l['path'])]
            a=l['start']; length=l['duration']
            if l['kind']=='overlay':
                width=max(2,int(w*l['width'])//2*2); x=int(w*l['x']); y=int(h*l['y'])
                filters.append(f'[{i}:v:0]trim=duration={length},setpts=PTS-STARTPTS+{a}/TB,scale={width}:-2,format=rgba[ov{i}]')
                end_x=int(w*l['end_x']); end_y=int(h*l['end_y'])
                expr_x=f'{x}+({end_x-x})*(t-{a})/{length}'; expr_y=f'{y}+({end_y-y})*(t-{a})/{length}'
                filters.append(f'[{v}][ov{i}]overlay=x={expr_x}:y={expr_y}:eval=frame:eof_action=pass:repeatlast=0:enable=between(t\\,{a}\\,{a+length})[v{i}]')
                v=f'v{i}'
            else:
                delay=round(a*1000); filters.append(f'[{i}:a:0]atrim=duration={length},asetpts=PTS-STARTPTS,aresample=48000,aformat=channel_layouts=stereo,volume={l["volume"]},adelay={delay}:all=1,apad[a{i}]'); aud.append(f'a{i}')
        if len(aud)>1:
            filters.append(''.join(f'[{x}]' for x in aud)+f'amix=inputs={len(aud)}:duration=first:normalize=0,alimiter=limit=0.95[aout]')
        args+=['-filter_complex',';'.join(filters),'-map',f'[{v}]' if v!='0:v:0' else v,'-map','[aout]' if len(aud)>1 else '0:a:0','-t',str(total),'-c:v','libx264','-preset','veryfast','-pix_fmt','yuv420p','-c:a','aac','-ar','48000','-movflags','+faststart',str(folder/'final.mp4')]
        progress('Compositing independent timed layers'); ff(args)
        actual=duration(probe(folder/'final.mp4'))
        if abs(actual-total)>.3: raise RuntimeError('Composite duration mismatch')
        return finalize(folder/'final.mp4',out)
