"""Bounded execution of approved scene design tasks, with persistent validated results."""
import copy,json
from pathlib import Path
from production_journal import atomic
from motion_studio import motion_workspace_root
from motion_compiler import plan as design,validate
from creative_core import digest
from orchestrator import invoke_provider,provider_capabilities

def eligible(scene):
    return scene.get('selected',True) and scene.get('route')=='original-motion' and not scene.get('originalScene')

def prepare(plan,options=None,progress=lambda s:None,designer=design):
    p=copy.deepcopy(plan)
    if options is None:return p,{'calls':0,'reused':0,'completed':0}
    if not isinstance(options,dict) or options.get('approved') is not True:raise PermissionError('Approve scene design task budget')
    if p.get('therapy',False):raise PermissionError('External scene design blocked for therapy-safe projects')
    provider=options.get('provider','antigravity')
    if provider not in ('antigravity','codex','claude'):raise ValueError('Select one scene design provider')
    limit=options.get('maxCalls',3)
    if type(limit) is not int or not 1<=limit<=12:raise ValueError('Budget must be 1–12 calls')
    from timeline_bridge import EXTENDED_PRESETS
    preset=p['project']['preset'];tasks=[]
    if preset not in EXTENDED_PRESETS:raise ValueError('Unsupported scene preset')
    for scene in p.get('scenes',[]):
        if eligible(scene):
            # Only send approved visible scene text, not project paths, footage or transcript.
            title=scene.get('title','');items=scene.get('items',[])
            if not isinstance(title,str) or not title.strip() or len(title)>80 or not isinstance(items,list) or len(items)>3 or any(not isinstance(x,str) or len(x)>80 for x in items):raise ValueError('Invalid approved scene text')
            seconds=scene['duration']
            if isinstance(seconds,bool) or not isinstance(seconds,(int,float)) or not 2<=seconds<=15:raise ValueError('Invalid scene duration')
            brief=title+' — '+'; '.join(items)
            if scene.get('artStyle'):
                from art_direction import style_for
                brief+='; visual palette: '+json.dumps(style_for(scene['artStyle']))+'; consistent art direction across scenes.'
            key=digest([1,provider,preset,float(seconds),brief])
            tasks.append((scene,brief,key))
    folder=motion_workspace_root()/'creative-design-cache';folder.mkdir(parents=True,exist_ok=True)
    def cached(key,scene):
        path=folder/(key+'.json')
        if not path.is_file() or path.is_symlink() or path.stat().st_size>100000:return None
        try:
            data=validate(json.loads(path.read_text(encoding='utf-8')))
            if data['preset']==preset and abs(data['duration']-scene['duration'])<.001:return data
        except (ValueError,KeyError,TypeError,OSError):pass
        return None
    pending={key for scene,brief,key in tasks if cached(key,scene) is None}
    if len(pending)>limit:raise ValueError(f'{len(pending)} uncached design tasks exceed approved budget of {limit}; select fewer original-motion scenes')
    report={'calls':0,'reused':0,'completed':0,'provider':provider}
    for scene,brief,key in tasks:
        found=cached(key,scene)
        if found is None:
            if report['calls']>=limit:raise RuntimeError('Design budget exhausted')
            report['calls']+=1
            progress(f"Scene design execution: {report['calls']}/{limit} ({provider})")
            found=validate(designer(brief,preset,scene['duration'],provider))
            if scene.get('artStyle'):
                from art_direction import recolor
                found=recolor(found,scene['artStyle'])
            if found['preset']!=preset or abs(found['duration']-scene['duration'])>.001:raise ValueError('Design dimensions/timing mismatch')
            atomic(folder/(key+'.json'),found)
        else:report['reused']+=1
        scene['originalScene']=found;report['completed']+=1
    # Cache only validated designs; bound storage and let users clear explicitly.
    rows=sorted((f for f in folder.glob('*.json') if f.is_file() and not f.is_symlink()),key=lambda f:f.stat().st_mtime,reverse=True)
    for f in rows[256:]:f.unlink(missing_ok=True)
    return p,report

def cache_status(clear=False):
    folder=motion_workspace_root()/'creative-design-cache'
    rows=[f for f in folder.glob('*.json') if f.is_file() and not f.is_symlink() and len(f.stem)==64]
    if clear:
        for f in rows:f.unlink()
        rows=[]
    return {'designs':len(rows)}

def connection_doctor(provider,approved=False,ask=invoke_provider):
    if provider not in ('claude','antigravity','codex'):raise ValueError('Unknown CLI')
    if approved is not True:raise PermissionError('Approve one account connection task')
    if not provider_capabilities()['providers'][provider]['installed']:return {'provider':provider,'ready':False,'status':'not-installed'}
    try:
        result=ask(provider,'Connection check only. Return exactly {"manarah":"ok"}. No tools.',timeout=90,retries=0)
        return {'provider':provider,'ready':result=={'manarah':'ok'},'status':'verified' if result=={'manarah':'ok'} else 'invalid-response'}
    except Exception as e:
        return {'provider':provider,'ready':False,'status':'failed','errorType':type(e).__name__,'note':'Check login, quota, connectivity and CLI compatibility. No retry.'}
