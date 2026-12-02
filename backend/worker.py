"""JSON-only worker for Electron. All paths selected by main process; no GUI."""
import sys,json,os,sqlite3,time,traceback
from pathlib import Path
from engine import video_info,probe,duration,apply_plan
from motion import create_motion
from providers import eleven_voice,transcribe
from production import inventory,process_clip,inspect_media,render_motion_project,render_blender,comfy_generate,launch_openmontage,launch_weftcut
from intelligence import analyze,local_plan,collaborative_plan,reference_profile,render_review
from mcp_bridge import catalog,tool_call
from artistic_review import review_loop
from engine_registry import readiness
from neural_character import generate_mesh,muse_lipsync,render_mesh
from ai_production import semantic_context,team_plan,quality_repair
from manarah_projects import save_version,list_versions,get_version,write_manifest,read_manifest
from manarah_shorts import candidates,export_short
from manarah_stt import status as speech_status,install_speech
from manarah_mastering import measure_audio,mastering,encoder_inventory,transcode_hardware
from captions import read_srt,save_srt,retime,project_captions
from character_studio import animate_character,generate_character,validate_image
from storyboard import draft,produce
from manarah_workflow import template,preview,prepare,batch,from_script
from advanced import setup_engines,eleven_login,eleven_cli_voice,neural,install,extended_inventory

def progress(s): print(s,file=sys.stderr,flush=True)
def db():
    connection=sqlite3.connect(os.environ.get('MANARAH_DB',str(Path.home()/'.manarah-projects.sqlite')))
    connection.execute('CREATE TABLE IF NOT EXISTS projects (name TEXT PRIMARY KEY, data TEXT NOT NULL, updated REAL NOT NULL)')
    return connection

def execute(op,d):
    if op=='probe':
        x=probe(d['path']);return {'duration':duration(x),'streams':x['streams']}
    if op=='character_animate':return animate_character(d['reference'],d['expression'],d['audio'],d['output'],d.get('preset','landscape'),d.get('threshold',.035),progress)
    if op=='character_generate':return generate_character(d['reference'],d['workflow'],d['prompt'],d['output'],int(d.get('port',8188)),progress)
    if op=='captions_read':return read_srt(d['path'])
    if op=='captions_save':return save_srt(d['cues'],d['output'])
    if op=='captions_retime':return save_srt(retime(read_srt(d['path']),d['ranges']),d['output'])
    if op=='captions_project':return project_captions(d['project'],d['output'],d.get('model','small'),d.get('language','ar'),progress)
    if op=='audio_measure':return measure_audio(d['path'])
    if op=='audio_master':return mastering(d['source'],d['output'],progress)
    if op=='encoders':return encoder_inventory(progress)
    if op=='encode':return transcode_hardware(d['source'],d['output'],d['encoder'],progress)
    if op=='speech_status':return speech_status()
    if op=='speech_install':return install_speech(progress)
    if op=='shorts_candidates':return candidates(d['source'],d['subtitles'],d.get('minimum',15),d.get('maximum',45),d.get('limit',5))
    if op=='shorts_export':return export_short(d['source'],d['subtitles'],d['start'],d['end'],d['output'],d.get('fit','cover'),d.get('focus',.5),progress)
    if op=='project_manifest_write':return write_manifest(d['project'],d['name'],d['output'])
    if op=='project_manifest_read':return read_manifest(d['path'])
    if op=='engine_setup':return setup_engines(bool(d.get('core',True)),bool(d.get('detect',False)),progress,bool(d.get('tools',False)))
    if op=='semantic_context':return semantic_context(d['project'],d.get('vision',''),bool(d.get('speech',False)),progress=progress)
    if op=='team_plan':return team_plan(d['project'],d['brief'],d.get('provider','both'),d.get('vision',''),bool(d.get('speech',False)),d.get('model',''),progress)
    if op=='quality_repair':return quality_repair(d['project'],d['output'],progress)
    if op=='mesh_generate':return generate_mesh(d['reference'],d['output'],bool(d.get('texture',False)),int(d.get('port',8081)),progress)
    if op=='mesh_render':return render_mesh(d['source'],d['output'],progress)
    if op=='muse_lipsync':return muse_lipsync(d['reference'],d['audio'],d['folder'],d['executable'],d['output'],progress)
    if op=='production_readiness':return readiness()
    if op=='artistic_review':return review_loop(d['project'],d['brief'],d['model'],d['output'],progress)
    if op=='inventory': return extended_inventory()
    if op=='install': return install(d['kind'])
    if op=='eleven_login': return eleven_login()
    if op=='neural':return neural(d['source'],d['output'],d['executable'],d['kind'],progress)
    if op=='render': return render_review(d['project'],d['output'],progress)
    if op=='story_draft':return draft(d['brief'],d['agent'])
    if op=='story_produce':return produce(d['story'],d['output'],d.get('preset','landscape'),d.get('visual','motion'),d.get('workflow'),d.get('voice',''),progress)
    if op=='preview':return preview(d['project'],d['output'],progress)
    if op=='template':return template(d['project'],d['name'])
    if op=='batch':return batch(d['project'],d['outputs'],progress)
    if op=='prepare':return prepare(d['project'],d.get('brief',''),d.get('agent','local'),d.get('model',''),progress)
    if op=='motion': return create_motion(d['scenes'],d['output'],d.get('preset','landscape'),d.get('seconds',4))
    if op=='analyze': return analyze(d['project'],d.get('model',''),progress=progress)
    if op=='plan':
        p=d['project'];obs=analyze(p,d.get('model',''),progress=progress);plan=local_plan(p,obs) if d.get('agent')=='local' else collaborative_plan(p,d['brief'],obs,d.get('agent','both'),progress)
        return {'observations':obs,'plan':plan,'project':apply_plan(p,plan)}
    if op=='reference':return reference_profile(d['path'])
    if op=='review':return inspect_media(d['path'])
    if op=='effect':return process_clip(d['source'],d['output'],d['effect'])
    if op=='voice':return {'output':eleven_voice(d['text'],d['voice'],d['output']) if os.environ.get('ELEVENLABS_API_KEY') else eleven_cli_voice(d['text'],d['voice'],d['output'])}
    if op=='transcribe':return {'output':transcribe(d['path'],d['output'],d.get('model','small'),d.get('language','ar'))}
    if op=='comfy':return comfy_generate(d['workflow'],d['output'],int(d.get('port',8188)),progress=progress)
    if op=='blender':return render_blender(d['source'],d['output'],int(d.get('fps',30)))
    if op in ('hyperframes','remotion'):return render_motion_project(op,d['folder'],d['output'],d.get('entry',''),d.get('composition',''))
    if op=='openmontage':return {'pid':launch_openmontage(d['folder'],d['agent']).pid}
    if op=='weftcut':return {'pid':launch_weftcut(d['executable']).pid}
    if op=='mcp_list':return catalog(d['executable'])
    if op=='mcp_call':return tool_call(d['executable'],d['name'],d['arguments'])
    if op.startswith('character_profile_'):
        with db() as conn:
            conn.execute('CREATE TABLE IF NOT EXISTS characters (name TEXT PRIMARY KEY, data TEXT NOT NULL)')
            if op=='character_profile_save':
                profile=d['profile'];name=str(profile['name']).strip()[:100]
                if not name:raise ValueError('Character name required')
                validate_image(profile['reference'])
                if profile.get('expression'):validate_image(profile['expression'])
                value={'name':name,'reference':profile['reference'],'expression':profile.get('expression',''),'voice':str(profile.get('voice',''))[:80],'description':str(profile.get('description',''))[:2000]}
                conn.execute('INSERT INTO characters VALUES(?,?) ON CONFLICT(name) DO UPDATE SET data=excluded.data',(name,json.dumps(value,ensure_ascii=False)))
                return value
            if op=='character_profile_list':return [json.loads(row[0]) for row in conn.execute('SELECT data FROM characters ORDER BY name')]
    if op.startswith('project_'):
        with db() as conn:
            if op=='project_save':
                name=str(d['name']).strip()[:120]
                if not name: raise ValueError('Project name required')
                return save_version(conn,name,d['project'])
            if op=='project_versions':return list_versions(conn,d['name'])
            if op=='project_version_load':return get_version(conn,d['name'],d['version'])
            if op=='project_list':return [{'name':n,'updated':t} for n,t in conn.execute('SELECT name,updated FROM projects ORDER BY updated DESC')]
            if op=='project_load':
                row=conn.execute('SELECT data FROM projects WHERE name=?',(d['name'],)).fetchone()
                if not row:raise ValueError('Project not found')
                return json.loads(row[0])
    raise ValueError('Unknown operation')
if __name__=='__main__':
    try:
        payload=json.load(sys.stdin); value=execute(payload['op'],payload.get('data',{})); print(json.dumps({'ok':True,'value':value},ensure_ascii=False))
    except Exception as e:
        print(json.dumps({'ok':False,'error':str(e)},ensure_ascii=False))
