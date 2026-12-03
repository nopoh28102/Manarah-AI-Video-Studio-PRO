"""Declarative, editable original motion scenes, compiled to ASS and real FFmpeg video.
No model-generated executable code, paths, URLs, fonts or filter expressions."""
import json
import math
import re
import uuid
from pathlib import Path
from creative_core import numeric, short
from engine import ff, probe, duration
from production import finalize
from motion_studio import motion_workspace_root
from timeline_bridge import EXTENDED_PRESETS

KINDS=('text','rect','circle','line')
def color(v):
    if not isinstance(v,str) or not re.fullmatch(r'#[0-9a-fA-F]{6}',v):raise ValueError('Expected hex RGB color')
    return v.upper()

def validate(scene):
    if not isinstance(scene,dict) or set(scene)-{'version','name','preset','duration','background','elements'}:raise ValueError('Unknown scene fields')
    if scene.get('version')!=1 or scene.get('preset') not in EXTENDED_PRESETS:raise ValueError('Unsupported scene format')
    seconds=numeric(scene.get('duration'),2,20)
    elements=scene.get('elements')
    if not isinstance(elements,list) or not 1<=len(elements)<=24:raise ValueError('Use 1–24 elements')
    result={'version':1,'name':short(scene.get('name','Original motion'),80),'preset':scene['preset'],'duration':seconds,'background':color(scene.get('background')),'elements':[]}
    for item in elements:
        if not isinstance(item,dict) or set(item)-{'kind','text','color','width','height','fontSize','keyframes'} or item.get('kind') not in KINDS:raise ValueError('Invalid element fields')
        e={'kind':item['kind'],'color':color(item.get('color')),'width':numeric(item.get('width',.3),.005,1),'height':numeric(item.get('height',.1),.005,1),'fontSize':numeric(item.get('fontSize',.06),.015,.18)}
        if e['kind']=='text':
            e['text']=short(item.get('text',''),120)
            if not e['text']:raise ValueError('Text element is empty')
        keys=item.get('keyframes')
        if not isinstance(keys,list) or not 2<=len(keys)<=8:raise ValueError('Each element needs 2–8 keyframes')
        e['keyframes']=[]
        previous=-1
        for k in keys:
            if not isinstance(k,dict) or set(k)!={'t','x','y','scale','opacity'}:raise ValueError('Invalid keyframe fields')
            t=numeric(k['t'],0,seconds)
            if t-previous<.05:raise ValueError('Keyframes must be ordered and separated')
            previous=t
            e['keyframes'].append({'t':t,'x':numeric(k['x'],0,1),'y':numeric(k['y'],0,1),'scale':numeric(k['scale'],.1,3),'opacity':numeric(k['opacity'],0,1)})
        result['elements'].append(e)
    return result

def starter(title,points,preset,seconds):
    seconds=numeric(seconds,2,20);title=short(title,80)
    if not title or not isinstance(points,list) or len(points)>4:raise ValueError('Enter title and up to four points')
    pts=[short(p,80) for p in points if short(p,80)]
    def frames(x,y,start):
        return [{'t':start,'x':x,'y':min(.98,y+.06),'scale':.96,'opacity':0},
                {'t':start+.4,'x':x,'y':y,'scale':1,'opacity':1},
                {'t':seconds,'x':x,'y':y,'scale':1,'opacity':1}]
    elements=[{'kind':'rect','color':'#25B6AA','width':.18,'height':.012,'keyframes':frames(.5,.15,0)},
        {'kind':'text','text':title,'color':'#FFFFFF','fontSize':.075,'keyframes':frames(.5,.26,.1)}]
    for i,p in enumerate(pts):
        y=.43+i*.12;start=.3+i*.2
        elements.extend([{'kind':'rect','color':'#203A51','width':.76,'height':.10,'keyframes':frames(.5,y,start)},
          {'kind':'text','text':p,'color':'#F4F7FB','fontSize':.042,'keyframes':frames(.5,y,start+.08)}])
    return validate({'version':1,'name':title,'preset':preset,'duration':seconds,'background':'#102235','elements':elements})

def plan(brief,preset,seconds,provider='local-deterministic',model=''):
    brief=short(brief,1500);seconds=numeric(seconds,2,20)
    if not brief:raise ValueError('Enter motion brief')
    if provider=='local-deterministic':
        return starter(brief[:80],[],preset,seconds)
    from orchestrator import invoke_provider
    prompt=('Design an original motion composition using only JSON. Never write code or use tools. '
            'Return object {version:1,name:string,preset:string,duration:number,background:"#RRGGBB",elements:[{kind:"text|rect|circle|line",text:"only for text",color:"#RRGGBB",width:0.4,height:0.1,fontSize:0.05,keyframes:[{t:0,x:0.5,y:0.5,scale:1,opacity:0},{t:1,x:0.5,y:0.5,scale:1,opacity:1},{t:duration,x:0.5,y:0.5,scale:1,opacity:1}]}]}. '
            'All coordinates and dimensions normalized. 2–8 increasing keyframes per element, 1–24 elements. Text <= 120 chars. '
            'Do not invent claims or statistics. Build visually coherent typography and diagram elements. '
            +json.dumps({'brief':brief,'preset':preset,'duration':seconds},ensure_ascii=False))
    if provider not in ('codex','claude','antigravity','collaborative','collaborative-parallel'):raise ValueError('Unknown motion planner')
    raw=invoke_provider(provider,prompt,model=model,retries=0)
    raw['preset']=preset;raw['duration']=seconds
    return validate(raw)

def ts(t):
    n=round(t*100);return f'{n//360000}:{n//6000%60:02}:{n//100%60:02}.{n%100:02}'
def bgr(hex):
    return hex[5:7]+hex[3:5]+hex[1:3]
def draw(kind,w,h):
    a=round(w/2);b=round(h/2)
    if kind in ('rect','line'):
        return f'm {-a} {-b} l {a} {-b} {a} {b} {-a} {b}'
    pts=[(round(a*math.cos(2*math.pi*i/40)),round(b*math.sin(2*math.pi*i/40))) for i in range(40)]
    return 'm %d %d l '%pts[0]+' '.join(f'{x} {y}' for x,y in pts[1:])
def ass(scene):
    s=validate(scene);w,h=EXTENDED_PRESETS[s['preset']]
    rows=['[Script Info]','ScriptType: v4.00+',f'PlayResX: {w}',f'PlayResY: {h}','WrapStyle: 2',
      '[V4+ Styles]','Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding',
      'Style: Object,Arial,40,&H00FFFFFF,&H00FFFFFF,&H00000000,&H00000000,0,0,0,0,100,100,0,0,1,0,0,5,0,0,0,1',
      '[Events]','Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text']
    for i,e in enumerate(s['elements']):
        istext=e['kind']=='text'
        body=e.get('text','').replace('\\','／').replace('{','(').replace('}',')') if istext else draw(e['kind'],w*e['width'],h*e['height'])
        for a,b in zip(e['keyframes'],e['keyframes'][1:]):
            d=round((b['t']-a['t'])*1000)
            x1,y1,x2,y2=round(a['x']*w),round(a['y']*h),round(b['x']*w),round(b['y']*h)
            alpha=lambda k:f"{round((1-k['opacity'])*255):02X}"
            tag=(r'\an5'+fr"\move({x1},{y1},{x2},{y2},0,{d})"+fr"\1c&H{bgr(e['color'])}&"+fr"\alpha&H{alpha(a)}&"
                +fr"\fscx{a['scale']*100:.2f}\fscy{a['scale']*100:.2f}"+fr"\t(0,{d},\alpha&H{alpha(b)}&\fscx{b['scale']*100:.2f}\fscy{b['scale']*100:.2f})")
            tag+=fr"\fs{round(min(w,h)*e['fontSize'])}" if istext else r'\p1'
            rows.append(f"Dialogue: {i},{ts(a['t'])},{ts(b['t'])},Object,,0,0,0,,{{{tag}}}{body}")
    return '\n'.join(rows)+'\n'

def render(scene,progress=lambda s:None):
    s=validate(scene)
    root=motion_workspace_root()/('original-motion-'+uuid.uuid4().hex);root.mkdir(parents=True)
    w,h=EXTENDED_PRESETS[s['preset']]
    (root/'scene.json').write_text(json.dumps(s,ensure_ascii=False,indent=2),encoding='utf-8')
    (root/'scene.ass').write_text(ass(s),encoding='utf-8')
    tmp=root/'candidate.mp4';out=root/'motion.mp4'
    progress('Compile independent motion elements and keyframes')
    ff(['-f','lavfi','-i',f"color=c=0x{s['background'][1:]}:s={w}x{h}:r=30:d={s['duration']}",
        '-vf','ass=scene.ass','-an','-c:v','libx264','-pix_fmt','yuv420p','-movflags','+faststart',str(tmp)],cwd=root)
    r=finalize(tmp,out);tmp.unlink()
    if abs(r['duration']-s['duration'])>.1:raise RuntimeError('Motion timing verification failed')
    return {**r,'renderer':'declarative-motion','engineMetadata':{'engine':'manarah-motion','projectPath':str(root),'templateId':'original-scene-v1','version':1,'editableProps':{'scene':s}}}
