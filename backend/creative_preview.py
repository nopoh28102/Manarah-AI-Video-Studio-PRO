"""Render actual before/after candidates; compare evidence, never auto-commit."""
import re
import uuid
import math
import json
import hashlib
from pathlib import Path
from engine import run,tool,probe,duration
from timeline_bridge import render_v2,timeline_total_duration,migrate_to_v2
from motion_studio import motion_workspace_root
from creative_core import digest,simulate
from manarah_mastering import measure_audio
from director_creative import compare,validate_model

def dependencies(project):
    paths=[c['path'] for c in project.get('clips',[])]+[l['path'] for l in project.get('layers',[]) if l.get('path')]
    paths.extend(project[k] for k in ('music','subtitles') if project.get(k))
    for grade in [project.get('colorGrade',{}),*[c.get('colorGrade',{}) for c in project.get('clips',[])]]:
        if grade.get('lutPath'):paths.append(grade['lutPath'])
    rows=[]
    for p in sorted(set(paths)):
        f=Path(p).resolve(strict=True);s=f.stat()
        rows.append([str(f),s.st_size,s.st_mtime_ns,s.st_ctime_ns])
    return digest(rows)

def technical(path):
    info=probe(path);d=duration(info)
    if not math.isfinite(d) or d<=0:raise ValueError('Invalid candidate duration')
    _,log=run([tool('ffmpeg'),'-hide_banner','-nostdin','-i',str(path),'-an',
        '-vf','blackdetect=d=0.4:pix_th=0.10:pic_th=0.98,freezedetect=n=-60dB:d=2',
        '-f','null','-'],timeout=300)
    black=[]
    for a,b in re.findall(r'black_start:([0-9.eE+-]+)\s+black_end:([0-9.eE+-]+)',log):
        black.append({'start':round(float(a),3),'end':round(float(b),3)})
    frozen=[]
    for a,b in re.findall(r'freeze_start:\s*([0-9.eE+-]+).*?freeze_end:\s*([0-9.eE+-]+)',log,re.S):
        frozen.append({'start':round(float(a),3),'end':round(float(b),3)})
    # A final freeze may be reported without an end marker.
    starts=re.findall(r'freeze_start:\s*([0-9.eE+-]+)',log)
    if len(starts)>len(frozen):frozen.append({'start':round(float(starts[-1]),3),'end':round(d,3)})
    audio=measure_audio(path)
    v=next(s for s in info['streams'] if s['codec_type']=='video')
    return {'duration':d,'width':v['width'],'height':v['height'],'blackIntervals':black[:50],
        'staticIntervals':frozen[:50],'audio':audio,'note':'Detected black/static intervals can be intentional. Review, do not automatically remove.'}

def preview(project,plan,model='',progress=lambda s:None):
    if plan.get('base')!=digest(project):raise ValueError('Timeline changed; re-plan')
    if model:validate_model(model)
    if model and plan.get('therapy',True):raise PermissionError('Cloud image review blocked for therapy-safe projects')
    candidate=simulate(project,plan['commands'],plan.get('therapy',True))
    before=migrate_to_v2(project)
    if max(timeline_total_duration(before),timeline_total_duration(candidate))>120:raise ValueError('Compare sections of at most two minutes')
    if not before['clips']:raise ValueError('Import video before comparison')
    if max(len(before['clips']),len(candidate['clips']))>40:raise ValueError('Compare at most 40 clips')
    source=dependencies(project)
    stage=motion_workspace_root()/('creative-preview-'+uuid.uuid4().hex);stage.mkdir(parents=True)
    results=[]
    for label,p in [('before',before),('after',candidate)]:
        progress('Render actual '+label+' candidate using final compositor')
        path=stage/(label+'.mp4')
        res=render_v2(p,path,progress=progress)
        results.append({'label':label,'output':str(path),'duration':res['duration'],'technical':technical(path)})
    if source!=dependencies(project):raise RuntimeError('Source media changed during preview; rebuild')
    rating={'choice':'undetermined','reason':'Human comparison required'}
    if model and abs(results[0]['duration']-results[1]['duration'])<=.15:
        try:rating=compare(results[0]['output'],results[1]['output'],'Compare the reviewed edit commands: '+json.dumps(plan['commands'],ensure_ascii=False),model)
        except Exception:rating={'choice':'undetermined','reason':'Cloud frame review unavailable; human comparison required'}
    return {'base':plan['base'],'planDigest':digest(plan),'source':source,'candidates':results,
        'rating':rating,'humanApprovalRequired':True}
