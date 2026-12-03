"""Manarah local non-destructive video engine. Python 3.10+; FFmpeg with libass."""
import json, math, os, re, shutil, subprocess, tempfile
from pathlib import Path

PRESETS={'landscape':(1920,1080),'portrait':(1080,1920),'square':(1080,1080),'draft':(640,360),'uhd':(3840,2160),'preview_portrait':(360,640),'preview_square':(480,480)}

def _known_windows_paths(name):
    if os.name != 'nt':
        return []
    appdata = Path(os.environ.get('APPDATA', ''))
    local = Path(os.environ.get('LOCALAPPDATA', ''))
    home = Path.home()
    prog = Path(os.environ.get('ProgramFiles', r'C:\Program Files'))
    table = {
        'ffmpeg': [Path(r'C:\ffmpeg\bin\ffmpeg.exe')],
        'ffprobe': [Path(r'C:\ffmpeg\bin\ffprobe.exe')],
        'blender': sorted(prog.glob('Blender Foundation/Blender */blender.exe'), reverse=True),
        'hyperframes': [appdata / 'npm' / 'hyperframes.cmd', appdata / 'npm' / 'hyperframes.exe'],
        'elevenlabs': [appdata / 'npm' / 'elevenlabs.cmd', appdata / 'npm' / 'elevenlabs.exe'],
        'agy': [local / 'agy' / 'bin' / 'agy.exe', home / '.local' / 'bin' / 'agy.exe'],
        'codex': [local / 'Programs' / 'OpenAI' / 'Codex' / 'bin' / 'codex.exe', appdata / 'npm' / 'codex.cmd'],
        'claude': [home / '.local' / 'bin' / 'claude.exe', appdata / 'npm' / 'claude.cmd'],
        'node': [prog / 'nodejs' / 'node.exe'],
        'git': [prog / 'Git' / 'cmd' / 'git.exe'],
    }
    return [str(p) for p in table.get(name, []) if p.is_file()]

def _saved_custom_path(name):
    import sqlite3
    db_file = Path(os.environ.get('MANARAH_DB', str(Path.home() / '.manarah-projects.sqlite')))
    if not db_file.is_file():
        return None
    try:
        conn = sqlite3.connect(db_file)
        try:
            row = conn.execute('SELECT path FROM engine_paths WHERE engine_id=?', (name,)).fetchone()
            if row and row[0] and Path(row[0]).is_file():
                return row[0]
        finally:
            conn.close()
    except Exception:
        return None
    return None

def tool(name):
    custom = _saved_custom_path(name)
    if custom:
        return custom
    path = shutil.which(name)
    if path:
        return path
    for cand in _known_windows_paths(name):
        return cand
    raise RuntimeError(f'{name} not found on PATH or standard install locations')

def run(args, cwd=None, timeout=1800):
    p=subprocess.run(args,cwd=cwd,stdin=subprocess.DEVNULL,capture_output=True,encoding='utf-8',errors='replace',timeout=timeout)
    if p.returncode: raise RuntimeError(p.stderr[-4000:] or f'Exit {p.returncode}')
    return p.stdout,p.stderr

def probe(path):
    return json.loads(run([tool('ffprobe'),'-v','error','-show_format','-show_streams','-of','json',str(Path(path).resolve())],timeout=60)[0])

def duration(info):
    d=float(info['format']['duration'])
    if not math.isfinite(d) or d<=0: raise ValueError('Invalid media duration')
    return d

def video_info(path):
    info=probe(path)
    if not any(s['codec_type']=='video' for s in info['streams']): raise ValueError('Video stream required')
    return info

def save_project(path, project):
    path=Path(path).resolve(); path.parent.mkdir(parents=True,exist_ok=True)
    with tempfile.NamedTemporaryFile(mode='w',encoding='utf-8',dir=path.parent,delete=False) as f:
        name=f.name; json.dump(project,f,ensure_ascii=False,indent=2)
    os.replace(name,path)

def validate(project):
    clips=project.get('clips',[])
    if not 1<=len(clips)<=200: raise ValueError('Add 1–200 clips')
    if project.get('preset','landscape') not in PRESETS: raise ValueError('Invalid preset')
    normalized=[]
    for c in clips:
        p=Path(c['path']).resolve(strict=True); info=video_info(p); d=duration(info)
        a=float(c.get('start',0)); b=float(c.get('end',d))
        if not all(map(math.isfinite,(a,b))) or not 0<=a<b<=d+.02 or b-a<.15: raise ValueError(f'Invalid trim: {p.name}')
        normalized.append((p,a,min(b,d),any(s['codec_type']=='audio' for s in info['streams'])))
    return normalized

def ff(args, cwd=None):
    from adaptive_performance import ffmpeg_args
    return run([tool('ffmpeg'),'-hide_banner','-nostdin','-y','-loglevel','error',*ffmpeg_args(args)],cwd)

def silence(path, threshold=-35, minimum=.65):
    if not -80<=threshold<=0 or not .1<=minimum<=30: raise ValueError('Invalid silence settings')
    info=video_info(path); d=duration(info)
    if not any(s['codec_type']=='audio' for s in info['streams']): return []
    _,log=run([tool('ffmpeg'),'-hide_banner','-nostdin','-i',str(Path(path).resolve()),'-vn','-af',f'silencedetect=n={threshold}dB:d={minimum}','-f','null','-'])
    cuts=[]; start=None
    for match in re.finditer(r'silence_(start|end):\s*([\d.eE+\-]+)',log):
        val=max(0,min(d,float(match.group(2))))
        if match.group(1)=='start': start=val
        elif start is not None: cuts.append((start,val)); start=None
    if start is not None: cuts.append((start,d))
    return cuts

def speech_ranges(start,end,intervals,padding=.12):
    pos=start; result=[]
    for a,b in sorted(intervals):
        a=max(start,a+padding); b=min(end,b-padding)
        if b<=a or b<=pos: continue
        if a-pos>=.15: result.append((pos,a))
        pos=max(pos,b)
    if end-pos>=.15: result.append((pos,end))
    return result

def ass_title(text,w,h):
    text=str(text).replace('\\','／').replace('{','(').replace('}',')').replace('\r',' ').replace('\n',' ')[:160]
    size=max(22,h//13)
    return f'''[Script Info]
ScriptType: v4.00+
PlayResX: {w}
PlayResY: {h}
WrapStyle: 0
[V4+ Styles]
Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding
Style: Title,Arial,{size},&H00FFFFFF,&H00FFFFFF,&H00392018,&H80392018,-1,0,0,0,100,100,0,0,3,12,0,8,48,48,60,1
[Events]
Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text
Dialogue: 0,0:00:00.00,0:00:04.00,Title,,0,0,0,,{{\\fad(350,450)}}{text}
'''

def measurable_loudness(inputs, mix=None, cwd=None):
    """Check the actual mixed signal before normalizing. Silent media must stay silent."""
    norm='loudnorm=I=-16:TP=-1.5:LRA=11:print_format=json'
    filters=['-filter_complex',mix+','+norm+'[a]','-map','[a]'] if mix else ['-map','0:a:0','-af',norm]
    _,log=run([tool('ffmpeg'),'-hide_banner','-nostdin','-loglevel','info',*inputs,*filters,'-vn','-f','null','-'],cwd,timeout=1800)
    matches=re.findall(r'\{[^{}]*"input_i"[^{}]*\}',log,re.S)
    if not matches:raise RuntimeError('Loudness measurement missing')
    info=json.loads(matches[-1])
    return all(math.isfinite(float(info[key])) for key in ('input_i','input_tp','input_thresh'))

def render(project, output, progress=lambda s:None):
    clips=validate(project); w,h=PRESETS[project.get('preset','landscape')]
    out=Path(output).resolve(); out.parent.mkdir(parents=True,exist_ok=True)
    if out.suffix.lower()!='.mp4': raise ValueError('Output must be MP4')
    music=Path(project['music']).resolve(strict=True) if project.get('music') else None
    subs=Path(project['subtitles']).resolve(strict=True) if project.get('subtitles') else None
    if out in [c[0] for c in clips]+[music,subs]: raise ValueError('Cannot overwrite source media')
    gain=float(project.get('music_volume',.12))
    if not math.isfinite(gain) or not 0<=gain<=1: raise ValueError('Invalid music volume')
    fit=project.get('fit','contain');focus=float(project.get('focus',.5))
    if fit not in ('contain','cover') or not math.isfinite(focus) or not 0<=focus<=1:raise ValueError('Invalid framing')
    with tempfile.TemporaryDirectory(prefix='manarah-',dir=out.parent) as folder:
        tmp=Path(folder); names=[]
        for i,(p,a,b,audio) in enumerate(clips):
            progress(f'Clip {i+1}/{len(clips)}'); name=f'clip{i:03}.mp4'; names.append(name)
            vf=f'scale={w}:{h}:force_original_aspect_ratio=decrease:force_divisible_by=2,pad={w}:{h}:(ow-iw)/2:(oh-ih)/2,setsar=1,fps=30'
            if fit=='cover':vf=f'scale={w}:{h}:force_original_aspect_ratio=increase:force_divisible_by=2,crop={w}:{h}:(iw-ow)*{focus}:(ih-oh)/2,setsar=1,fps=30'
            if project.get('grade'): vf+=',eq=contrast=1.05:saturation=1.08:brightness=0.01'
            args=['-ss',str(a),'-i',str(p)]
            if not audio: args+=['-f','lavfi','-i','anullsrc=r=48000:cl=stereo']
            af='aresample=48000,apad' if not audio else 'aresample=48000:async=1:first_pts=0'
            if audio and project.get('clean_audio',True): af='highpass=f=70,lowpass=f=14000,afftdn=nf=-25,acompressor=threshold=0.125:ratio=2.5,'+af
            ff(args+['-t',str(b-a),'-map','0:v:0','-map','0:a:0' if audio else '1:a:0','-vf',vf,'-af',af,'-c:v','libx264','-preset','veryfast','-crf','20','-pix_fmt','yuv420p','-threads','2','-c:a','aac','-ar','48000','-ac','2',name],tmp)
        (tmp/'concat.txt').write_text(''.join(f"file '{n}'\n" for n in names),encoding='utf-8')
        ff(['-f','concat','-safe','1','-i','concat.txt','-c','copy','joined.mp4'],tmp)
        progress('Compositing titles, captions and sound')
        args=['-i','joined.mp4']; vf=[]
        if project.get('title'):
            (tmp/'title.ass').write_text(ass_title(project['title'],w,h),encoding='utf-8'); vf.append('ass=title.ass')
        if subs:
            if subs.suffix.lower()!='.srt': raise ValueError('Use UTF-8 SRT captions')
            shutil.copyfile(subs,tmp/'captions.srt'); vf.append("subtitles=captions.srt:force_style='Alignment=2,FontSize=22,Outline=2,MarginV=24'")
        norm='loudnorm=I=-16:TP=-1.5:LRA=11'
        if music and gain>0:
            args+=['-stream_loop','-1','-i',str(music)]
            mix=f'[1:a]volume={gain}[bed];[0:a][bed]amix=inputs=2:duration=first:normalize=0'
            can_normalize=measurable_loudness(args,mix,tmp)
            args+=['-filter_complex',mix+(','+norm if can_normalize else ',alimiter=limit=0.95')+'[a]','-map','0:v:0','-map','[a]']
        else:
            can_normalize=any(c[3] for c in clips) and measurable_loudness(args,cwd=tmp)
            args+=['-map','0:v:0','-map','0:a:0']
            if can_normalize:args+=['-af',norm]
        if not can_normalize:progress('Silent or unmeasurable audio preserved without loudness normalization')
        args+=(['-vf',','.join(vf),'-c:v','libx264','-preset','veryfast','-crf','18','-threads','2'] if vf else ['-c:v','copy'])
        ff(args+['-c:a','aac','-ar','48000','-b:a','192k','-movflags','+faststart','final.mp4'],tmp)
        info=video_info(tmp/'final.mp4'); expected=sum(b-a for _,a,b,_ in clips); actual=duration(info)
        if abs(actual-expected)>max(.25,len(clips)*.12): raise RuntimeError(f'Duration check failed: {actual:.2f} vs {expected:.2f}')
        ff(['-i','final.mp4','-f','null','-'],tmp)
        os.replace(tmp/'final.mp4',out)
        progress(f'Exported: {out}')
        return {'duration':actual,'expected':expected,'width':w,'height':h,'decoded':True,'output':str(out)}

def apply_plan(project, plan):
    if not isinstance(plan,dict) or not isinstance(plan.get('clips'),list): raise ValueError('Invalid plan')
    old=validate(project); result=[]
    for c in plan['clips']:
        i=c['index']; a=float(c['start']); b=float(c['end'])
        if type(i) is not int or not 0<=i<len(old): raise ValueError('Invalid clip index')
        p,lo,hi,_=old[i]
        if not all(map(math.isfinite,(a,b))) or not lo<=a<b<=hi+.001: raise ValueError('Plan exceeds selected source range')
        result.append({'path':str(p),'start':a,'end':b})
    updated={**project,'clips':result}; validate(updated); return updated
