"""Read-only unified production checklist. No network, no paid calls."""
import math,re
from pathlib import Path
from engine import probe,duration,tool
from executive_director import ROUTES
from timeline_bridge import timeline_total_duration
from virtual_stage import validate as stage_validate

def inspect(plan,voice='',character=None,auto_design=False,quality_mode='off',quality_calls=0):
    if not isinstance(plan,dict) or plan.get('mode') not in ('idea','raw'):raise ValueError('Invalid production plan')
    p=plan['project'];mode=plan['mode'];rows=[];issues=[];voices=0;designs=0
    selected=[(i,s) for i,s in enumerate(plan.get('scenes',[])) if s.get('selected',True)]
    if mode=='idea' and not selected:issues.append('Select at least one scene')
    if len(selected)>24:issues.append('At most 24 selected scenes')
    total=timeline_total_duration(p) if mode=='raw' else 0
    if mode=='raw' and total<=0:issues.append('Import source video')
    def present(path,kind='file'):
        if not isinstance(path,str) or not path:return False
        x=Path(path)
        return x.is_dir() if kind=='folder' else x.is_file()
    for i,s in selected:
        r=s.get('route','auto');errors=[];warnings=[];seconds=s.get('duration')
        valid=not isinstance(seconds,bool) and isinstance(seconds,(int,float)) and math.isfinite(seconds) and 2<=seconds<=15
        if not valid:errors.append('Scene duration must be 2–15 seconds')
        if not isinstance(s.get('title'),str) or not s['title'].strip():errors.append('Missing scene title')
        if r not in ROUTES:errors.append('Unknown visual route')
        if r=='virtual-stage':
            try:
                stage_validate({**(s.get('virtualStage') or {}),'preset':p['preset'],'duration':seconds,'title':s.get('title','')})
                tool('blender')
            except Exception:errors.append('3D stage requires installed Blender and 2–8 second planned shot')
            warnings.append('Low-resolution CPU animation; long narration can hold last frame, up to 20 seconds total; no lip sync')
        if r in ('local-media','blender','mesh-3d') and not present(s.get('path') if r=='local-media' else s.get('source')):errors.append('Select source media')
        if r=='comfy' and not present(s.get('workflow')):errors.append('Select trusted workflow')
        if r=='remotion' and (not present(s.get('folder'),'folder') or not s.get('entry') or not s.get('composition')):errors.append('Select trusted Remotion project and composition')
        if r=='stock' and not s.get('stock'):errors.append('Select licensed stock asset')
        cast=s.get('cast') or character or {}
        if r in ('character-2d','musetalk'):
            if mode!='idea':errors.append('Character dialogue requires idea mode')
            if not present(cast.get('reference')):errors.append('Select actor reference')
            if r=='character-2d' and not present(cast.get('expression')):errors.append('Select actor expression')
            if r=='musetalk' and (not present(cast.get('folder'),'folder') or not present(cast.get('executable'))):errors.append('Select MuseTalk installation')
        v=s.get('voiceId') or (cast.get('voiceProfile') if r in ('character-2d','musetalk') else '') or voice
        audio_seconds=None
        if mode=='idea' and s.get('audio'):
            try:
                info=probe(s['audio'])
                if not any(t['codec_type']=='audio' for t in info['streams']):raise ValueError()
                audio_seconds=duration(info)
                maximum=20 if r in ('virtual-stage','original-motion') else 60
                if audio_seconds+.15>maximum:errors.append('Recording exceeds route duration limit')
            except Exception:errors.append('Audio recording unreadable')
        elif mode=='idea' and v and s.get('narration'):
            if not re.fullmatch(r'[A-Za-z0-9_-]{1,80}',v):errors.append('Invalid voice ID')
            voices+=1
            warnings.append('Generated narration length unknown until ElevenLabs responds')
        elif r in ('character-2d','musetalk'):errors.append('Select dialogue recording or voice and narration')
        if auto_design and r=='original-motion' and not s.get('originalScene'):designs+=1
        if valid:
            if mode=='idea':total+=max(seconds,(audio_seconds+.15) if audio_seconds else 0)
            else:
                start=s.get('start')
                if isinstance(start,bool) or not isinstance(start,(int,float)) or not math.isfinite(start) or start<0 or start+seconds>total+.01:errors.append('Scene outside timeline')
        rows.append({'scene':i+1,'route':r,'duration':seconds,'audioSeconds':audio_seconds,'errors':errors,'warnings':warnings})
    return {'ready':not issues and not any(x['errors'] for x in rows),'issues':issues,'scenes':rows,'estimatedSeconds':round(total,2),'voiceRequests':voices,'designRequestsUpperBound':designs,'qualityCallsBudget':quality_calls if quality_mode=='cloud' else 0,'note':'Local preflight only. Estimates exclude unknown generated narration, stock downloads, science and sound requests; authentication not verified.'}
