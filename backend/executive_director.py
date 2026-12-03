"""A bounded, reviewable director: shared edit plan, renderer routing and one final NLE timeline."""
import copy
import hashlib
import json
import math
import os
import re
import shutil
import uuid
from contextlib import contextmanager
from pathlib import Path
from captions import read_srt, save_srt, project_captions
from engine import validate, speech_ranges, probe, duration, ff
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
from production import new_output, finalize, render_blender, comfy_generate
from motion_studio import remotion_render_with_props
from neural_character import render_mesh, muse_lipsync
from pro_engines import animate_character_pro
from director_creative import validate_model, compare, grade_alternative
from director_camera import detect as detect_camera
from intelligence_pro import analyze_reference_style
import sound_director
from production_journal import Journal

ROUTES=('auto','motion','manim-2d','manim-network','manim-orbit','opus-title','local-media','stock','original-motion','virtual-stage','remotion','blender','mesh-3d','comfy','character-2d','musetalk')
KEYS=('PIXABAY_API_KEY','PEXELS_API_KEY','ELEVENLABS_API_KEY')
@contextmanager
def scoped_keys(keys,values):
    previous={k:os.environ.get(k) for k in KEYS}
    try:
        for k in KEYS: os.environ.pop(k,None)
        for k in keys:
            if values.get(k): os.environ[k]=values[k]
        yield
    finally:
        for k in KEYS:
            os.environ.pop(k,None)
            if previous[k] is not None:os.environ[k]=previous[k]

def root():
    p=motion_workspace_root()/('director-'+uuid.uuid4().hex)
    p.mkdir(parents=True)
    return p

def simple(project):
    return all(c.get('speed',1)==1 and not c.get('reverse') and not c.get('freezeFrame') and
        (c.get('transitionIn') or {}).get('type','none')=='none' and not c.get('keyframes') and not c.get('engineMetadata')
        for c in project.get('clips',[]))

def plan_raw(project,brief,provider='local-deterministic',density=3,trim=False,transcribe=False,therapy=True,vision='',progress=lambda s:None,camera_python='',reference=''):
    p=migrate_to_v2(project)
    if vision and therapy:raise PermissionError('Cloud image analysis is disabled for therapy-safe projects')
    if len(p['clips'])>200 or timeline_total_duration(p)>900: raise ValueError('Work in sections of at most 15 minutes')
    if provider not in ('local-deterministic','codex','claude','antigravity','collaborative','collaborative-parallel'): raise ValueError('Unsupported director provider')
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
    if reference:
        ref=analyze_reference_style(reference)
        p['colorGrade']={**p['colorGrade'],**ref['recommendedColorGrade']}
        notes.append('Reference color style applied; no reference footage copied.')
    if camera_python and not therapy:
        w,h=EXTENDED_PRESETS[p['preset']]
        count=0
        for c in p['clips'][:30]:
            if c.get('speed',1)!=1 or c.get('reverse') or c.get('freezeFrame') or c.get('crop'):continue
            try:
                track=detect_camera(c['path'],c['start'],c['end'],p['preset'],w/h,camera_python)
                if track:c['cameraTrack']=track;count+=1
            except Exception as exc:
                notes.append('Camera analysis unavailable: '+type(exc).__name__);break
        notes.append(f'Local face-aware camera tracks: {count}. Multi-face/uncertain samples retained unchanged.')
    elif camera_python:
        notes.append('Face reframing disabled in therapy-safe mode to protect interaction context.')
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
    from story_intelligence import build_evidence
    evidence=build_evidence(p,report)
    scenes=plan_cues(cues,total,density,provider,context=clean(brief,1500),evidence=evidence)['scenes'] if cues and total>=2 else []
    for s in scenes:
        s.update(route=s.get('route','auto'),selected=True)
    return {'mode':'raw','brief':clean(brief,8000),'project':p,'scenes':scenes,'analysis':report,
        'notes':notes,'reviewRequired':True,'total':total,'provider':provider,'therapy':therapy}

def plan_idea(brief,preset='landscape',provider='local-deterministic',progress=lambda s:None):
    if preset not in EXTENDED_PRESETS or not 1<=len(str(brief).strip())<=8000: raise ValueError('Enter a valid script or production brief')
    if provider not in ('local-deterministic','codex','claude','antigravity','collaborative','collaborative-parallel','collaborative-specialists','both'): raise ValueError('Unsupported director provider')
    if provider=='local-deterministic':
        # Do not invent educational/medical claims: use the user's supplied script verbatim.
        chunks=[' '.join(t.split()) for t in re.split(r'[\n]+',brief) if t.strip()]
        if any(len(t)>600 for t in chunks):raise ValueError('Each script paragraph must fit 600 characters; split long narration into scenes')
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
          'templateId':sc.get('templateId','educational-explainer'),'duration':round(float(sc.get('seconds',5)),3),'route':sc.get('route','auto'),'sfxPrompt':sc.get('sfxPrompt',''),'selected':True})
    design={} if provider=='local-deterministic' else {'colorGrade':session['blueprint']['colorGrade'],'audioMaster':session['blueprint']['audioMaster']}
    return {'mode':'idea','brief':clean(brief,8000),'project':migrate_to_v2({'preset':preset,'clips':[],'layers':[],**design}),
      'scenes':scenes,'decisions':decisions,'specialistTasks':session.get('specialistTasks',[]) if provider!='local-deterministic' else [],'notes':['Offline uses supplied script; cloud planning requires factual review.'],'reviewRequired':True,'provider':provider}

def plan_blueprint(blueprint,preset):
    from orchestrator import _validate_blueprint
    if preset not in EXTENDED_PRESETS:raise ValueError('Invalid preset')
    bp=_validate_blueprint(blueprint)
    scenes=[]
    for s in bp['scenes']:
        scenes.append({'title':clean(s['title'],80),'items':[clean(x,80) for x in s['items'][:3]],'narration':s['narration'],
          'templateId':s['templateId'],'duration':s['seconds'],'route':s.get('route','auto'),'sfxPrompt':s.get('sfxPrompt',''),'selected':True})
    return {'mode':'idea','brief':bp['title'],'project':migrate_to_v2({'preset':preset,'clips':[],'layers':[],
       'colorGrade':bp['colorGrade'],'audioMaster':bp['audioMaster']}),'scenes':scenes,'reviewRequired':True,'provider':'local-deterministic'}

def choose_route(scene,manim_ready,opus_ready):
    requested=scene.get('route','auto')
    if requested not in ROUTES: raise ValueError('Unknown visual route')
    if requested!='auto': return requested
    if manim_ready and scene.get('templateId')=='scientific-diagram' and scene.get('items') and scene['duration']>=3: return 'manim-2d'
    if opus_ready and scene.get('templateId') in ('intro-opener','animated-title','kinetic-typography') and not scene.get('items'):return 'opus-title'
    return 'motion'

def _visual(scene,seconds,preset,stage,progress,keys=None,character=None,audio=None):
    route=choose_route(scene,manim_status()['installed'],bool(opus_status()['ready']) if scene.get('templateId') in ('intro-opener','animated-title','kinetic-typography') else False)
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
    if route=='virtual-stage':
        from virtual_stage import render,validate
        config=validate({**(scene.get('virtualStage') or {}),'title':title,'preset':preset,'duration':min(seconds,8)})
        return render(config,progress,hold_to=seconds)
    if route=='original-motion':
        from motion_compiler import starter,render,validate as validate_scene
        if seconds>20:raise ValueError('Original motion scenes support up to 20 seconds; split long narration')
        scene_data=scene.get('originalScene')
        if scene_data:
            design=validate_scene(scene_data)
            if design['preset']!=preset:raise ValueError('Original motion design must match project aspect')
            if abs(design['duration']-seconds)>.1:
                ratio=seconds/design['duration'];design['duration']=seconds
                for element in design['elements']:
                    for k in element['keyframes']:k['t']*=ratio
                design=validate_scene(design)
        elif scene.get('artStyle'):
            from art_direction import styled_scene
            design=styled_scene(title,items,preset,seconds,scene['artStyle'],tpl)
        else:design=starter(title,items,preset,seconds)
        return render(design,progress)
    if route=='local-media':
        src=Path(scene['path']).resolve(strict=True)
        info=probe(src)
        if not any(x.get('codec_type')=='video' for x in info['streams']): raise ValueError('Selected asset is not visual media')
        still=src.suffix.lower() in ('.jpg','.jpeg','.png','.webp','.bmp')
        return {'output':str(src),'duration':seconds if still else duration(info),'renderer':'local-media','kind':'image' if still else 'overlay'}
    if route in ('remotion','blender','mesh-3d','comfy','character-2d','musetalk'):
        out=stage/('external-'+uuid.uuid4().hex+'.mp4')
        if route=='remotion':
            r=remotion_render_with_props(scene['folder'],scene['entry'],scene['composition'],out,{'title':title,'items':items},progress)
        elif route=='blender':
            r=render_blender(scene['source'],out)
        elif route=='mesh-3d':
            r=render_mesh(scene['source'],out,progress)
        elif route=='comfy':
            # Only substitute a literal prompt token inside an explicitly selected trusted local graph.
            from storyboard import graph_with_prompt
            graph=json.loads(Path(scene['workflow']).read_text(encoding='utf-8'))
            path=stage/('graph-'+uuid.uuid4().hex+'.json')
            path.write_text(json.dumps(graph_with_prompt(graph,title+' — '+'; '.join(items)),ensure_ascii=False),encoding='utf-8')
            r=comfy_generate(path,out,progress=progress)
        elif route=='character-2d':
            if not audio:raise ValueError('Character scenes require approved dialogue audio or generated narration')
            c=character or {}
            r=animate_character_pro(c['reference'],c['expression'],audio,out,preset if preset in ('landscape','portrait','square','uhd','draft') else 'landscape',bg_color=scene.get('stageColor','#122031'),progress=progress,shot=scene.get('shot','medium'))
        else:
            if not audio:raise ValueError('MuseTalk requires approved dialogue audio or generated narration')
            c=character or {}
            r=muse_lipsync(c['reference'],audio,c['folder'],c['executable'],out,progress)
        if route in ('character-2d','musetalk') and r['duration']<seconds-.10:
            # Preserve full-size talking character, extending only the last image through the silent tail.
            padded=stage/('character-padded-'+uuid.uuid4().hex+'.mp4')
            ff(['-i',r['output'],'-an','-vf',f"tpad=stop_mode=clone:stop_duration={max(0,seconds-r['duration']):.4f}",'-t',str(seconds),'-c:v','libx264','-pix_fmt','yuv420p',str(padded)])
            r={**r,'output':str(padded),'duration':duration(probe(padded))}
        return {**r,'renderer':route}
    if route=='stock':
        asset=scene.get('stock',{})
        if asset.get('provider')=='commons':
            result=commons_import(asset['id'],0,seconds,progress=progress)
        else:
            with scoped_keys(('PIXABAY_API_KEY','PEXELS_API_KEY'),keys or {}):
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
    for event in events[:24]:
        t,sound,volume=event[:3]
        if not 0<=t<total-.15: continue
        src=Path(get_sfx_path(sound)); dst=stage/('cue-'+uuid.uuid4().hex+src.suffix)
        shutil.copyfile(src,dst)
        length=min(duration(probe(dst)),total-t)
        if length>=.1:p['layers'].append({'kind':'audio','path':str(dst),'start':t,'duration':length,'volume':volume,'trackId':'trk-audio-1'})

def execute(plan,output,voice='',music=False,sfx=False,full_frame=False,encoder='libx264',science=False,science_provider='local-deterministic',progress=lambda s:None,creative_model='',character=None,sound_options=None,execution_options=None,quality_options=None):
    keys={k:os.environ.get(k) for k in KEYS}
    stage=root()
    count=sum(1 for s in plan.get('scenes',[]) if isinstance(s,dict) and s.get('selected',True))
    if count>24:raise ValueError('Too many scenes')
    journal=Journal(stage,plan.get('mode'),count,science,music or sfx,design=execution_options is not None)
    try:
        with scoped_keys((),keys):
            result=_execute(plan,output,voice,music,sfx,full_frame,encoder,science,science_provider,progress,creative_model,character,keys,sound_options,stage,journal,execution_options,quality_options)
        journal.complete();return {**result,'runId':stage.name,'taskGraph':journal.data}
    except Exception as e:
        journal.fail(e);raise

def _execute(plan,output,voice,music,sfx,full_frame,encoder,science,science_provider,progress,creative_model,character,keys,sound_options,stage,journal,execution_options,quality_options):
    output=new_output(output)
    if encoder=='auto':
        from manarah_mastering import encoder_inventory
        choices=encoder_inventory(progress)
        encoder=next((e for e in ('h264_qsv','h264_nvenc','h264_amf','libx264') if choices.get(e,{}).get('available')),None)
        if not encoder:raise RuntimeError('No usable video encoder found')
        progress('Verified final encoder: '+encoder)
    if encoder not in ('libx264','h264_qsv','h264_nvenc','h264_amf'):raise ValueError('Unsupported encoder')
    if creative_model:validate_model(creative_model)
    if creative_model and plan.get('therapy',False):raise PermissionError('Cloud image review is disabled for therapy-safe projects')
    from creative_quality import QualityLoop,settings as quality_settings
    qopts=quality_settings(quality_options,plan.get('therapy',False),bool(creative_model))
    quality_loop=QualityLoop(qopts) if qopts else None
    if plan.get('mode') not in ('idea','raw'): raise ValueError('Invalid director mode')
    scenes=[s for s in plan.get('scenes',[]) if s.get('selected',True)]
    if len(scenes)>24: raise ValueError('Too many scenes')
    ids=[(s.get('stock',{}).get('provider'),s.get('stock',{}).get('kind'),s.get('stock',{}).get('id')) for s in scenes if s.get('route')=='stock']
    if len(ids)!=len(set(ids)):raise ValueError('Select each stock asset only once; reuse downloaded local assets instead')
    if plan.get('mode')=='raw' and any(s.get('route') in ('character-2d','musetalk') for s in scenes):
        raise ValueError('Character dialogue routes are available in idea mode only')
    p=migrate_to_v2(plan['project']); preset=p['preset']
    if preset not in EXTENDED_PRESETS: raise ValueError('Invalid preset')
    from adaptive_performance import preflight
    performance=preflight(plan,output,stage)
    journal.data['performance']=performance;journal.flush()
    progress('Performance: '+performance['effective']+' / '+str(performance['cpuThreads'])+' FFmpeg threads')
    for s in scenes:
        if s.get('route')=='virtual-stage':
            from virtual_stage import validate
            from engine import tool
            validate({**(s.get('virtualStage') or {}),'title':s['title'],'preset':preset,'duration':s['duration']})
            tool('blender')
            # Voice is an independent audio layer; longer speech can extend the static tail, not truncate.
    sound_opts=sound_director.settings(sound_options if music or sfx else None)
    if sound_opts['mode']!='local' and (music or sfx):
        if plan.get('therapy',False) and sound_opts['mode']=='video':raise ValueError('Do not upload therapy footage; use local or prompt-only sound design')
        sound_director.preflight(p,sound_opts,music,sfx)
    execution_report={'calls':0,'reused':0,'completed':0}
    if execution_options is not None:
        if not scenes:raise ValueError('Select scenes before approving external design')
        for s in scenes:
            if s.get('route','auto') not in ROUTES:raise ValueError('Unknown scene route')
            seconds=s.get('duration')
            if isinstance(seconds,bool) or not isinstance(seconds,(float,int)) or not math.isfinite(seconds) or not 2<=seconds<=15:raise ValueError('Invalid scene duration')
        from creative_execution import prepare
        journal.begin('design')
        plan,execution_report=prepare(plan,execution_options,progress)
        scenes=[s for s in plan['scenes'] if s.get('selected',True)]
        journal.data['designExecution']=execution_report
        journal.finish('design')
    decisions=[]; events=[]; cues=[]; notes=[]
    def log(stage_name,**data):
        decisions.append({'stage':stage_name,**data})
        (stage/'director.json').write_text(json.dumps({'mode':plan['mode'],'decisions':decisions},ensure_ascii=False,indent=2),encoding='utf-8')
    if science and scenes:
        journal.begin('evidence');review_required=False
        for i in range(0,len(scenes),6):
            batch=[{'claim':' — '.join([clean(s.get('title'),80),*s.get('items',[])]),'query':clean(s.get('evidenceQuery') or s.get('title'),200)} for s in scenes[i:i+6]]
            try: log('scientific-review',report=review_batch(batch,science_provider,progress))
            except Exception: review_required=True;log('scientific-review',status='review_failed',reviewRequired=True)
        journal.finish('evidence',review=True)
    if plan['mode']=='idea':
        if not scenes: raise ValueError('Select at least one scene')
        p['clips']=[];p['layers']=[];p.pop('subtitles',None)
    total=timeline_total_duration(p)
    creative_attempts=0
    if plan['mode']=='raw':journal.checkpoint(p)
    for i,s in enumerate(scenes):
        task=f'scene:{i+1}';journal.begin(task)
        seconds=float(s['duration'])
        if not math.isfinite(seconds) or not 2<=seconds<=15: raise ValueError('Invalid director scene duration')
        start=total if plan['mode']=='idea' else float(s['start'])
        if not math.isfinite(start) or start<0 or (plan['mode']=='raw' and start+seconds>total+.01): raise ValueError('Scene outside timeline')
        progress(f'Director scene {i+1}/{len(scenes)}')
        narration=clean(s.get('narration'),600)
        audio=None
        # Explicit per-scene cast snapshot takes precedence over the shared default.
        selected_character=s.get('cast') or character or {}
        if not isinstance(selected_character,dict):raise ValueError('Invalid cast selection')
        scene_voice=s.get('voiceId') or (selected_character.get('voiceProfile') if s.get('route') in ('character-2d','musetalk') else '') or voice
        if scene_voice and not s.get('audio') and not re.fullmatch(r'[A-Za-z0-9_-]{1,80}',scene_voice):raise ValueError('Invalid voice ID')
        if plan['mode']=='idea' and s.get('audio'):
            audio=Path(s['audio']).resolve(strict=True)
            info=probe(audio)
            if not any(t.get('codec_type')=='audio' for t in info['streams']):raise ValueError('Select an actual audio recording')
            seconds=max(seconds,duration(info)+.15)
            log('narration',scene=i,source='user-audio',duration=duration(info))
        elif plan['mode']=='idea' and scene_voice and narration:
            if not re.fullmatch(r'[A-Za-z0-9_-]{1,80}',scene_voice): raise ValueError('Invalid voice ID')
            from providers import eleven_voice
            from advanced import eleven_cli_voice
            audio=stage/('voice-'+str(i)+'.mp3')
            with scoped_keys(('ELEVENLABS_API_KEY',),keys):
                (eleven_voice if os.environ.get('ELEVENLABS_API_KEY') else eleven_cli_voice)(narration,scene_voice,audio)
            seconds=max(seconds,duration(probe(audio))+.15)
            log('narration',scene=i,source='elevenlabs',duration=duration(probe(audio)))
        requested=s.get('route','auto')
        if seconds>60:raise ValueError('Narration exceeds 60 seconds; shorten the scene')
        if requested=='virtual-stage' and seconds>20:raise ValueError('3D scene voice exceeds 20 seconds; shorten or split narration')
        if requested=='original-motion' and seconds>20:raise ValueError('Original motion voice exceeds 20 seconds; shorten or split narration')
        try:
            v=_visual(s,seconds,preset,stage,progress,keys,selected_character,audio)
        except Exception as e:
            if requested not in ('auto','manim-2d','manim-network','manim-orbit','opus-title'): raise
            log('visual-fallback',scene=i,requested=requested,reason=type(e).__name__)
            v=_visual({**s,'route':'motion'},seconds,preset,stage,progress)
        # At most two alternative renders per job, never rerun a paid or external generative engine.
        if creative_model and creative_attempts<2 and requested in ('auto','motion') and v.get('engineMetadata',{}).get('engine')=='hyperframes':
            creative_attempts+=1
            try:
                alt_id='infographic-steps' if s.get('templateId')!='infographic-steps' else 'educational-explainer'
                alt=_visual({**s,'route':'motion','templateId':alt_id},seconds,preset,stage,progress)
                if abs(alt['duration']-v['duration'])<=.15:
                    rating=compare(v['output'],alt['output'],plan.get('brief',''),creative_model)
                    log('scene-comparison',scene=i,**rating)
                    if rating['choice']=='after':v=alt
            except Exception as exc:log('scene-comparison',scene=i,choice='before',reason=type(exc).__name__,humanApprovalRequired=True)
        if quality_loop and requested=='original-motion':
            v=quality_loop.review(i,v,s.get('artStyle',''),progress)
            journal.data['creativeQuality']=quality_loop.summary();journal.flush()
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
                p['layers'].append({'kind':'audio','path':str(audio),'start':start,'duration':min(ad,actual),'volume':.9,'label':'Voice-over','trackId':sound_director.add_track(p,'voice')})
            if narration: cues.append({'start':start,'end':start+actual,'text':narration})
            total+=actual
        else:
            p['layers'].append({'kind':v.get('kind','motion'),'path':v['output'],'label':s['title'],'start':start,'duration':min(actual,seconds),
              'x':0 if full_frame else .55,'y':0 if full_frame else .06,'width':1 if full_frame else .4,
              'provenance':v.get('provenance'),'engineMetadata':v.get('engineMetadata')})
        renderer=v.get('renderer','motion')
        if plan.get('therapy',False):sound,volume='pop_soft',.08
        elif renderer=='opus-motion-library':sound,volume='whoosh_fast',.12
        elif renderer in ('manim','manim-deterministic-motion'):sound,volume='ding_highlight',.08
        else:sound,volume='pop_soft',.10
        events.append((start,sound,volume,clean(s.get('sfxPrompt'),500)))
        log('scene',scene=i,requested=requested,renderer=v.get('renderer','motion'),start=start,duration=min(actual,seconds),cast=clean(selected_character.get('name'),80) if requested in ('character-2d','musetalk') else '',shot=s.get('shot','medium') if requested=='character-2d' else (s.get('virtualStage',{}).get('shot','wide') if requested=='virtual-stage' else ''),animatedSeconds=v.get('animatedSeconds'))
        journal.checkpoint(p,cues if plan['mode']=='idea' else None)
        journal.finish(task)
    journal.begin('captions')
    if cues:
        dest=stage/'captions.srt';save_srt(cues,dest);p['subtitles']=str(dest)
    journal.checkpoint(p);journal.finish('captions')
    if music or sfx:
        journal.begin('sound')
        if sound_opts['mode']=='local':_add_sound(p,stage,events if sfx else [],music,progress)
        else:
            with scoped_keys(('ELEVENLABS_API_KEY',),keys):
                report=sound_director.apply(p,stage,sound_opts,music,sfx,events,plan.get('brief',''),progress)
            log('sound-design',**report)
        journal.checkpoint(p);journal.finish('sound')
    p=migrate_to_v2(p)
    journal.begin('render')
    # Keep project editable; quality loop may select a post-render audio correction, reported explicitly.
    progress('Director: assemble timeline, render, measure and repair')
    if creative_model:
        base=stage/'candidate-before.mp4'
        r=self_improve_quality_loop(p,base,'youtube',1,encoder,progress)
        selected=base
        try:
            candidate=grade_alternative(p,base,plan.get('brief',''),creative_model)
            if candidate:
                after=stage/'candidate-after.mp4'
                alt=self_improve_quality_loop(candidate,after,'youtube',1,encoder,progress)
                if abs(alt['duration']-r['duration'])<=.15:
                    rating=compare(base,after,plan.get('brief',''),creative_model)
                    log('final-comparison',**rating)
                    if rating['choice']=='after':p=candidate;r=alt;selected=after
        except Exception as exc:log('final-comparison',choice='before',reason=type(exc).__name__,humanApprovalRequired=True)
        r={**r,**finalize(selected,output)}
    else:
        r=self_improve_quality_loop(p,output,'youtube',1,encoder,progress)
    log('quality',repair=r.get('repair'),issues=r.get('issuesDetected'),humanApprovalRequired=True)
    (stage/'project.json').write_text(json.dumps(p,ensure_ascii=False,indent=2),encoding='utf-8')
    journal.checkpoint(p);journal.finish('render')
    return {**r,'project':p,'directorLog':decisions,'artDirection':plan.get('artDirection'),'performance':performance,'creativeQuality':quality_loop.summary() if quality_loop else None,'designExecution':execution_report,'reviewRequired':True,'manifest':str(stage/'director.json'),
      'notes':['Scientific and artistic judgment remains human-reviewed. Final audio repair can differ from editable project.']}
