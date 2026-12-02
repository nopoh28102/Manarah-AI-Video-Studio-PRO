"""Original animated text-card generator, local and deterministic (no AI model)."""
import math, os, tempfile
from pathlib import Path
from engine import PRESETS, ff, probe, duration

def clean(text):
    return str(text).replace('\\','／').replace('{','(').replace('}',')').replace('\n',' ').replace('\r',' ').strip()[:100]

def ts(seconds):
    cs=round(seconds*100); return f'{cs//360000}:{cs//6000%60:02}:{cs//100%60:02}.{cs%100:02}'

def create_motion(scenes, output, preset='landscape', seconds=4):
    scenes=[clean(t) for t in scenes if clean(t)]
    if not 1<=len(scenes)<=20 or not math.isfinite(seconds) or not 2<=seconds<=12 or preset not in PRESETS: raise ValueError('1–20 scenes, 2–12 seconds each, valid preset required')
    out=Path(output).resolve(); out.parent.mkdir(parents=True,exist_ok=True)
    if out.suffix.lower()!='.mp4': raise ValueError('Output must be MP4')
    w,h=PRESETS[preset]; total=seconds*len(scenes); sz=max(22,min(w,h)//10); margin=w//10
    ass=f'''[Script Info]
ScriptType: v4.00+
PlayResX: {w}
PlayResY: {h}
WrapStyle: 0
[V4+ Styles]
Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding
Style: Main,Arial,{sz},&H00FFFFFF,&H00FFFFFF,&H001F1820,&H00000000,-1,0,0,0,100,100,0,0,1,0,0,5,{margin},{margin},0,1
Style: Small,Arial,{max(14,sz//3)},&H00C2D5E8,&H00FFFFFF,&H001F1820,&H00000000,0,0,0,0,100,100,1,0,1,0,0,8,24,24,28,1
[Events]
Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text
'''
    for i,text in enumerate(scenes):
        start,end=ts(i*seconds),ts((i+1)*seconds); center=w//2; y=h//2
        ass+=f'Dialogue: 0,{start},{end},Main,,0,0,0,,{{\\move({center},{y+int(h*.035)},{center},{y},0,650)\\fad(380,420)}}{text}\n'
        ass+=f'Dialogue: 0,{start},{end},Small,,0,0,0,,MANARAH  /  {i+1:02} — {len(scenes):02}\n'
    with tempfile.TemporaryDirectory(prefix='motion-',dir=out.parent) as tmp:
        p=Path(tmp); (p/'motion.ass').write_text(ass,encoding='utf-8')
        vf=f'drawbox=x={int(w*.10)}:y={int(h*.22)}:w={int(w*.80)}:h={int(h*.56)}:color=0x304258:t=2,drawbox=x={int(w*.35)}:y={int(h*.70)}:w={int(w*.30)}:h={max(3,h//120)}:color=0xC9A274:t=fill,ass=motion.ass'
        ff(['-f','lavfi','-i',f'color=c=0x172333:s={w}x{h}:r=30:d={total}','-f','lavfi','-i','anullsrc=r=48000:cl=stereo','-t',str(total),'-vf',vf,'-c:v','libx264','-pix_fmt','yuv420p','-preset','veryfast','-threads','2','-c:a','aac','-movflags','+faststart','motion.mp4'],p)
        ff(['-i','motion.mp4','-f','null','-'],p); d=duration(probe(p/'motion.mp4')); os.replace(p/'motion.mp4',out)
    return {'output':str(out),'duration':d,'scenes':len(scenes),'width':w,'height':h}
