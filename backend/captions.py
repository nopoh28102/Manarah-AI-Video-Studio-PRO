"""SRT processing and accurate subtitle timing for non-destructive source cuts."""
import re, tempfile, math
from pathlib import Path
from engine import validate, ff
from providers import transcribe

def timestamp(text):
    m=re.fullmatch(r'(\d{1,4}):([0-5]\d):([0-5]\d)[,.](\d{3})',text.strip())
    if not m:raise ValueError('Invalid SRT timestamp')
    h,mn,s,ms=map(int,m.groups());return 3600*h+60*mn+s+ms/1000

def fmt(t):
    ms=max(0,round(t*1000));return f'{ms//3600000:02}:{ms//60000%60:02}:{ms//1000%60:02},{ms%1000:03}'

def read_srt(path):
    raw=Path(path).read_text(encoding='utf-8-sig')
    if len(raw)>4_000_000:raise ValueError('Subtitle file too large')
    cues=[]
    for block in re.split(r'\n\s*\n',raw.strip()):
        lines=block.strip().splitlines()
        idx=0 if lines and '-->' in lines[0] else 1
        if not lines or len(lines)<=idx:continue
        if '-->' not in lines[idx]:raise ValueError('Missing subtitle time range')
        a,b=lines[idx].split('-->',1);a=timestamp(a);b=timestamp(b.split()[0])
        text='\n'.join(lines[idx+1:]).strip()
        if b>a and text:cues.append({'start':a,'end':b,'text':text})
    return cues

def save_srt(cues,path):
    p=Path(path).resolve()
    if p.suffix.lower()!='.srt' or p.exists():raise ValueError('Choose a new SRT filename')
    p.parent.mkdir(parents=True,exist_ok=True)
    if not isinstance(cues,list) or len(cues)>10000:raise ValueError('Invalid cues')
    normalized=[]
    for c in cues:
        a=float(c['start']);b=float(c['end']);text=str(c['text']).strip()
        if not all(map(math.isfinite,[a,b])) or not 0<=a<b or b-a<.04 or not text or len(text)>2000:raise ValueError('Invalid caption')
        normalized.append((a,b,text))
    normalized.sort()
    data='\n\n'.join(f'{i}\n{fmt(a)} --> {fmt(b)}\n{text}' for i,(a,b,text) in enumerate(normalized,1))
    with p.open('x',encoding='utf-8') as f:f.write(data+'\n' if data else '')
    return {'output':str(p),'count':len(normalized)}

def retime(cues, ranges):
    """Map source cues through reordered/repeated source intervals, clipping boundary crossings."""
    result=[];pos=0.
    for a,b in ranges:
        if not 0<=a<b:raise ValueError('Invalid source range')
        for cue in cues:
            start=max(a,cue['start']);end=min(b,cue['end'])
            if end-start>=.04:result.append({'start':pos+start-a,'end':pos+end-a,'text':cue['text']})
        pos+=b-a
    return sorted(result,key=lambda x:(x['start'],x['end']))

def project_captions(project,output,model='small',language='ar',progress=lambda s:None):
    clips=validate(project)
    with tempfile.TemporaryDirectory(prefix='caption-') as d:
        folder=Path(d);pos=0;result=[]
        for i,(source,a,b,has_audio) in enumerate(clips):
            progress(f'Transcribing edited clip {i+1}/{len(clips)}')
            if has_audio:
                wav=folder/f'cut{i}.wav';srt=folder/f'cut{i}.srt'
                ff(['-ss',str(a),'-i',str(source),'-t',str(b-a),'-vn','-ac','1','-ar','16000',str(wav)])
                transcribe(wav,srt,model,language)
                for cue in read_srt(srt):
                    start=max(0,cue['start']);end=min(b-a,cue['end'])
                    if end-start>=.04:result.append({'start':start+pos,'end':end+pos,'text':cue['text']})
            pos+=b-a
        return save_srt(result,output)
