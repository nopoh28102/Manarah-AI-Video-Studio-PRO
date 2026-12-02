"""Reproducible local production operations: composite preview, templates, and batch output."""
import copy, json, math, os, tempfile
from pathlib import Path
from engine import validate, PRESETS, probe, duration
from multitrack import export_multitrack
from intelligence import analyze,local_plan,collaborative_plan,render_review
from motion import create_motion

TEMPLATES={
    'educational':{'preset':'landscape','grade':True,'clean_audio':True,'music_volume':.09,'title':'منارة | تعلم وتطور'},
    'reels':{'preset':'portrait','grade':True,'clean_audio':True,'music_volume':.08,'title':'منارة | معلومة سريعة'},
    'course':{'preset':'landscape','grade':False,'clean_audio':True,'music_volume':.04,'title':'منارة | الدرس'},
    'commercial':{'preset':'landscape','grade':True,'clean_audio':True,'music_volume':.16,'title':'منارة'}
}

def template(project,name):
    if name not in TEMPLATES:raise ValueError('Unknown template')
    return {**copy.deepcopy(project),**TEMPLATES[name]}

def preview(project,output,progress=lambda s:None):
    p=copy.deepcopy(project)
    # Preserve aspect ratio and all timing/layers. Only lower resolution.
    original=p.get('preset','landscape')
    p['preset']={'portrait':'preview_portrait','square':'preview_square'}.get(original,'draft')
    progress('Building composite proxy preview')
    return export_multitrack(p,output,progress)

def prepare(project,brief,agent='local',model='',progress=lambda s:None):
    obs=analyze(project,model,progress=progress)
    plan=local_plan(project,obs) if agent=='local' else collaborative_plan(project,brief,obs,agent,progress)
    from engine import apply_plan
    proposed=apply_plan(project,plan)
    # A retimed base changes layer and subtitle timing; don't silently apply.
    if project.get('layers') or project.get('subtitles') or project.get('music'):
        raise ValueError('Automatic source cutting requires a clean timeline. Add timed overlays/audio/captions after approving cuts.')
    return {'observations':obs,'plan':plan,'project':proposed}

def batch(project,outputs,progress=lambda s:None):
    if not isinstance(outputs,list) or not 1<=len(outputs)<=4:raise ValueError('Choose 1–4 exports')
    paths=[Path(item['output']).resolve() for item in outputs]
    if len(set(paths))!=len(paths) or any(p.exists() for p in paths):raise ValueError('Choose distinct unused output paths')
    if any(item['preset'] not in ('landscape','portrait','square','uhd') for item in outputs):raise ValueError('Invalid export preset')
    results=[]
    for i,item in enumerate(outputs):
        progress(f'Export {i+1}/{len(outputs)}: {item["preset"]}')
        p={**copy.deepcopy(project),'preset':item['preset']}
        results.append(render_review(p,item['output'],progress))
    return {'exports':results}

def from_script(scenes,output,preset='landscape',seconds=4,progress=lambda s:None):
    progress('Generating local animated title scenes')
    result=create_motion(scenes,output,preset,seconds)
    return result
