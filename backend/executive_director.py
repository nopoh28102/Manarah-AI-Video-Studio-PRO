"""A bounded, reviewable director: shared edit plan, renderer routing and one final NLE timeline."""
import copy
import hashlib
import json
import math
import os
import re
import shutil
import uuid
from pathlib import Path
from captions import read_srt, save_srt, project_captions
from engine import validate, speech_ranges, probe, duration
from intelligence_pro import semantic_analyze_pro
from manim_explainer import render as manim_render, status as manim_status
from motion_studio import hyperframes_create_project, hyperframes_render_project, motion_workspace_root, TEMPLATE_MAP
from opus_motion import opus_render_motion, opus_status
from orchestrator import run_12_agent_studio
from pro_engines import self_improve_quality_loop
from sfx_engine import get_sfx_path
from stock_providers import import_asset as commercial_import
from visual_stock import download as commons_import
from scientific_review import review_batch
from timeline_bridge import migrate_to_v2, timeline_total_duration, EXTENDED_PRESETS
from visual_explainer import plan_cues, clean

ROUTES=('auto','motion','manim-2d','manim-network','manim-orbit','opus-title','local-media','stock')
def root():
    p=motion_workspace_root()/('director-'+uuid.uuid4().hex)
    p.mkdir(parents=True)
    return p

def simple(project):
    return all(c.get('speed',1)==1 and not c.get('reverse') and not c.get('freezeFrame') and
        (c.get('transitionIn') or {}).get('type','none')=='none' and not c.get('keyframes') and not c.get('engineMetadata')
        for c in project.get('clips',[]))

def plan_raw(project,brief,provider='local-deterministic',density=3,trim=False,transcribe=False,therapy=True,vision='',progress=lambda s:None):
    p=migrate_to_v2(project)
    if len(p['clips'])>200 or timeline_total_duration(p)>900: raise ValueError('Work in sections of at most 15 minutes')
    if provider not in ('local-deterministic','codex','claude','gemini'): raise ValueError('Unsupported director provider')
    # Legacy analyzer accepts standard presets; preserve final output format.
    source={**p,'preset':'landscape'}
    progress('Director: inspect source shots, silence and visual/audio metrics')
    report=semantic_analyze_pro(source,therapy_safe=therapy,vision_model=vision,progress=progress)
    notes=[]
    if trim:
        if not simple(p) or p.get('layers') or p.get('subtitles') or p.get('music'):
            notes.append('Cuts skipped: existing timed assets or complex edit; preserve synchronization.')
        else:
            ranges={}
            for s in report['editingPlan']['cutSuggestions']:
                ranges.setdefault(s['clipIndex'],[]).append((s['start'],s['end']))
            new=[]
            for i,c in enumerate(p['clips']):
                spans=speech_ranges(c['start'],c['end'],ranges.get(i,[]),padding=.35)
                # Never discard an entire source clip or remove most of it on silence evidence alone.
                if not spans or sum(b-a for a,b in spans)<.5*(c['end']-c['start']): spans=[(c['start'],c['end'])]
                new.extend({**c,'id':'director-'+uuid.uuid4().hex[:12],'start':a,'end':b} for a,b in spans)
            if len(new)<=200: p['clips']=new
            else: notes.append('Cut plan exceeded clip budget; original retained.')
    total=timeline_total_duration(p)
    cues=[]
    if p.get('subtitles'):
        cues=read_srt(p['subtitles'])
    elif transcribe and simple(p):
        stage=root(); dest=stage/'captions.srt'
        project_captions({**p,'preset':'landscape'},dest,language='ar',progress=progress)
        cues=read_srt(dest)
        if cues: p['subtitles']=str(dest)
    elif transcribe:
        notes.append('Complex timeline requires already aligned SRT.')
    else: notes.append('No transcript: no semantic claims inferred from scene timing alone.')
    scenes=plan_cues(cues,total,density,provider)['scenes'] if cues and total>=2 else []
    for s in scenes:
        s.update(route='auto',selected=True)
    return {'mode':'raw','brief':clean(brief,8000),'project':p,'scenes':scenes,'analysis':report,
        'notes':notes,'reviewRequired':True,'total':total,'provider':provider,'therapy':therapy}

def plan_idea(brief,preset='landscape',provider='local-deterministic',progress=lambda s:None):
    if preset not in EXTENDED_PRESETS or not 1<=len(str(brief).strip())<=8000: raise ValueError('Enter a valid script or production brief')
    if provider not in ('local-deterministic','codex','claude','gemini','both'): raise ValueError('Unsupported director provider')
    if provider=='local-deterministic':
        # Do not invent educational/medical claims: use the user's supplied script verbatim.
        chunks=[clean(t,600) for t in re.split(r'[\n]+',brief) if t.strip()]
        if len(chunks)>12: raise ValueError('Split script into sections of up to 12 paragraphs')
        source=[{'title':t[:80],'narration':t,'items':[],'templateId':'educational-explainer','seconds':max(4,min(15,len(t.split())/2.3))} for t in chunks]
        decisions=[]
    else:
        session=run_12_agent_studio(brief,provider,progress=progress)
        source=session['blueprint']['scenes'];decisions=session['decisions']
    scenes=[]
    for sc in source:
        title=clean(sc.get('title'),80); items=[clean(x,80) for x in sc.get('items',[])[:3]]
        scenes.append({'title':title,'items':items,'narration':clean(sc.get('narration'),600),
          'templateId':sc.get('templateId','educational-explainer'),'duration':round(float(sc.get('seconds',5)),3),'route':'auto','selected':True})
    return {'mode':'idea','brief':clean(brief,8000),'project':migrate_to_v2({'preset':preset,'clips':[],'layers':[]}),
      'scenes':scenes,'decisions':decisions,'notes':['Offline uses supplied script; cloud planning requires factual review.'],'reviewRequired':True,'provider':provider}

def choose_route(scene,manim_ready,opus_ready):
    requested=scene.get('route','auto')
    if requested not in ROUTES: raise ValueError('Unknown visual route')
    if requested!='auto': return requested
    if manim_ready and scene.get('templateId')=='scientific-diagram' and scene.get('items') and scene['duration']>=3: return 'manim-2d'
    return 'motion'

def _visual(scene,seconds,preset,stage,progress):
    route=choose_route(scene,manim_status()['installed'],False)
    title=clean(scene.get('title'),80)
    items=scene.get('items',[])
    if not title or not isinstance(items,list) or len(items)>3 or any(not isinstance(i,str) for i in items): raise ValueError('Invalid scene text')
    items=[clean(x,80) for x in items]
    tpl=scene.get('templateId','educational-explainer')
    if tpl not in TEMPLATE_MAP: raise ValueError('Unknown motion template')
    if not 2<=seconds<=60: raise ValueError('Invalid scene duration')
    def motion():
        hf=hyperframes_create_project('director-'+uuid.uuid4().hex[:12],tpl,
            {'title':title,'subtitle':'','badge':'','items':items},seconds,preset)
        out=Path(hf['folder'])/'visual.mp4'
        return hyperframes_render_project(hf['folder'],out,progress)
    if route=='local-media':
        src=Path(scene['path']).resolve(strict=True)
        info=probe(src)
        if not any(x.get('codec_type')=='video' for x in info['streams']): raise ValueError('Selected asset is not visual media')
        still=src.suffix.lower() in ('.jpg','.jpeg','.png','.webp','.bmp')
        return {'output':str(src),'duration':seconds if still else duration(info),'renderer':'local-media','kind':'image' if still else 'overlay'}
    if route=='stock':
        asset=scene.get('stock',{})
        if asset.get('provider')=='commons':
            result=commons_import(asset['id'],0,seconds,progress=progress)
        else:
            result=commercial_import(asset['provider'],asset['kind'],asset['query'],asset['id'],0,seconds,progress)
        return {**result['scenes'][0],'renderer':asset['provider']}
    if route.startswith('manim-'):
        modes={'manim-2d':'process-2d','manim-network':'network-3d','manim-orbit':'orbit-3d'}
        if not manim_status()['installed']: raise RuntimeError('Manim unavailable')
        r=manim_render(modes[route],title,items,0,min(seconds,12),min(seconds,12),preset,progress)
        return {**r['scenes'][0],'renderer':'manim'}
    if route=='opus-title':
        if not opus_status()['ready']: raise RuntimeError('Opus unavailable')
        return opus_render_motion('stamp-slam',stage/('opus-'+uuid.uuid4().hex+'.mp4'),{'lines':[title]},fmt=preset if preset in ('portrait','square','landscape') else 'landscape',frames=round(seconds*30),progress=progress)
    return motion()

def _add_sound(p,stage,events,bed,progress):
    total=timeline_total_duration(p)
    if bed and not p.get('music'):
        src=Path(get_sfx_path('ambient_edu_pad')); target=stage/('music'+src.suffix)
        shutil.copyfile(src,target);p['music']=str(target);p['music_volume']=.07
        p['audioMaster']['ducking']=True
    for t in events[:24]:
        if not 0<=t<total-.15: continue
        src=Path(get_sfx_path('pop_soft')); dst=stage/('cue-'+uuid.uuid4().hex+src.suffix)
        shutil.copyfile(src,dst)
        length=min(duration(probe(dst)),total-t)
        if length>=.1:p['layers'].append({'kind':'audio','path':str(dst),'start':t,'duration':length,'volume':.12,'trackId':'trk-audio-1'})

def execute(plan,output,voice='',music=False,sfx=False,full_frame=False,encoder='libx264',science=False,science_provider='local-deterministic',progress=lambda s:None):
    if plan.get('mode') not in ('idea','raw'): raise ValueError('Invalid director mode')
    scenes=[s for s in plan.get('scenes',[]) if s.get('selected',True)]
    if len(scenes)>24: raise ValueError('Too many scenes')
    p=migrate_to_v2(plan['project']); preset=p['preset']
    if preset not in EXTENDED_PRESETS: raise ValueError('Invalid preset')
    stage=root(); decisions=[]; events=[]; cues=[]; notes=[]
    def log(stage_name,**data):
        decisions.append({'stage':stage_name,**data})
        (stage/'director.json').write_text(json.dumps({'mode':plan['mode'],'decisions':decisions},ensure_ascii=False,indent=2),encoding='utf-8')
    if science and scenes:
        for i in range(0,len(scenes),6):
            batch=[{'claim':' — '.join([clean(s.get('title'),80),*s.get('items',[])]),'query':clean(s.get('evidenceQuery') or s.get('title'),200)} for s in scenes[i:i+6]]
            try: log('scientific-review',report=review_batch(batch,science_provider,progress))
            except Exception: log('scientific-review',status='review_failed',reviewRequired=True)
    if plan['mode']=='idea':
        if not scenes: raise ValueError('Select at least one scene')
        p['clips']=[];p['layers']=[];p.pop('subtitles',None)
    total=timeline_total_duration(p)
    for i,s in enumerate(scenes):
        seconds=float(s['duration'])
        if not math.isfinite(seconds) or not 2<=seconds<=15: raise ValueError('Invalid director scene duration')
        start=total if plan['mode']=='idea' else float(s['start'])
        if not math.isfinite(start) or start<0 or (plan['mode']=='raw' and start+seconds>total+.01): raise ValueError('Scene outside timeline')
        progress(f'Director scene {i+1}/{len(scenes)}')
        narration=clean(s.get('narration'),600)
        audio=None
        if plan['mode']=='idea' and voice and narration:
            if not re.fullmatch(r'[A-Za-z0-9_-]{1,80}',voice): raise ValueError('Invalid voice ID')
            from providers import eleven_voice
            from advanced import eleven_cli_voice
            audio=stage/('voice-'+str(i)+'.mp3')
            (eleven_voice if os.environ.get('ELEVENLABS_API_KEY') else eleven_cli_voice)(narration,voice,audio)
            seconds=max(seconds,duration(probe(audio))+.15)
            if seconds>60: raise ValueError('Narration exceeds 60 seconds; shorten the scene')
        requested=s.get('route','auto')
        try:
            v=_visual(s,seconds,preset,stage,progress)
        except Exception as e:
            if requested not in ('auto','manim-2d','manim-network','manim-orbit','opus-title'): raise
            log('visual-fallback',scene=i,requested=requested,reason=type(e).__name__)
            v=_visual({**s,'route':'motion'},seconds,preset,stage,progress)
        actual=float(v['duration'])
        if not math.isfinite(actual) or actual<.15: raise RuntimeError('Invalid generated duration')
        # For idea, image and short stock assets are supporting overlays over a full-length original motion base.
        if plan['mode']=='idea':
            if v.get('kind')=='image' or actual<seconds-.12 or v.get('renderer') in ('pexels','pixabay','commons','local-media'):
                base=_visual({**s,'route':'motion'},seconds,preset,stage,progress)
                p['clips'].append({'path':base['output'],'start':0,'end':base['duration'],'volume':0,'engineMetadata':base.get('engineMetadata')})
                p['layers'].append({'kind':v.get('kind','overlay'),'path':v['output'],'start':start,'duration':min(actual,seconds),
                  'x':.55,'y':.08,'width':.4,'provenance':v.get('provenance'),'engineMetadata':v.get('engineMetadata')})
                actual=float(base['duration'])
            else:
                p['clips'].append({'path':v['output'],'start':0,'end':min(actual,seconds),'volume':0,'engineMetadata':v.get('engineMetadata')})
                actual=min(actual,seconds)
            if audio:
                ad=duration(probe(audio))
                if ad>actual+.1: raise RuntimeError('Narration would be truncated; regenerate scene')
                p['layers'].append({'kind':'audio','path':str(audio),'start':start,'duration':min(ad,actual),'volume':.9})
            if narration: cues.append({'start':start,'end':start+actual,'text':narration})
            total+=actual
        else:
            p['layers'].append({'kind':v.get('kind','motion'),'path':v['output'],'label':s['title'],'start':start,'duration':min(actual,seconds),
              'x':0 if full_frame else .55,'y':0 if full_frame else .06,'width':1 if full_frame else .4,
              'provenance':v.get('provenance'),'engineMetadata':v.get('engineMetadata')})
        events.append(start)
        log('scene',scene=i,requested=requested,renderer=v.get('renderer','motion'),start=start,duration=min(actual,seconds))
    if cues:
        dest=stage/'captions.srt';save_srt(cues,dest);p['subtitles']=str(dest)
    if music or sfx:_add_sound(p,stage,events if sfx else [],music,progress)
    p=migrate_to_v2(p)
    # Keep project editable; quality loop may select a post-render audio correction, reported explicitly.
    progress('Director: assemble timeline, render, measure and repair')
    r=self_improve_quality_loop(p,output,'youtube',1,encoder,progress)
    log('quality',repair=r.get('repair'),issues=r.get('issuesDetected'),humanApprovalRequired=True)
    (stage/'project.json').write_text(json.dumps(p,ensure_ascii=False,indent=2),encoding='utf-8')
    return {**r,'project':p,'directorLog':decisions,'reviewRequired':True,'manifest':str(stage/'director.json'),
      'notes':['Scientific and artistic judgment remains human-reviewed. Final audio repair can differ from editable project.']}
