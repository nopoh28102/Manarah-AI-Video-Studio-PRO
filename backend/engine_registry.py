"""Explicit production dependency preflight, with no automatic downloads or auth."""
import json,shutil,os
from pathlib import Path
from neural_character import local_http
from manarah_stt import status as speech_status
from advanced import extended_inventory

def service(port,endpoint,call=local_http):
    try:
        raw=call(port,endpoint,limit=2_000_000,timeout=3)
        data=json.loads(raw)
        return {'reachable':True,'response':data}
    except Exception as e:return {'reachable':False,'reason':str(e)[:250]}

def readiness(call=local_http):
    inv=extended_inventory()
    ollama=service(11434,'/api/tags',call);comfy=service(8188,'/system_stats',call);mesh=service(8081,'/health',call)
    models=[]
    if ollama['reachable']:
        models=[str(m.get('name','')) for m in ollama['response'].get('models',[]) if isinstance(m,dict)][:100]
    local={'reachable':ollama['reachable'],'models':models}
    cli={name:{'installed':bool(inv.get(name)),'authentication':'not tested'} for name in ('codex','claude','elevenlabs')}
    return {'core':{'ffmpeg':bool(inv.get('ffmpeg')),'ffprobe':bool(inv.get('ffprobe'))},
            'cli':cli,'ollama':local,'comfyui':{'reachable':comfy['reachable'],'models':'not tested'},
            'hunyuan3d':{'reachable':mesh['reachable'],'inference':'not tested'},'blender':{'installed':bool(inv.get('blender'))},
            'speech':speech_status(),'musetalk':{'ready':'requires a selected checkout and Python environment'},
            'routes':{'local_edit':bool(inv.get('ffmpeg') and inv.get('ffprobe')),
                      'local_text_agent':bool(models),'cloud_agent_cli':bool(inv.get('codex') or inv.get('claude')),
                      'generative_video':comfy['reachable'],'mesh_generation':mesh['reachable']},
            'note':'Reachability is not a successful inference. No automatic cloud fallback, model download or paid call.'}
