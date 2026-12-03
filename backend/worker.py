"""JSON-only worker for Electron. All paths selected by main process; no GUI."""
import sys,json,os,sqlite3,time,traceback
from contextlib import contextmanager, closing
if hasattr(sys.stdin,'reconfigure'): sys.stdin.reconfigure(encoding='utf-8',errors='replace')
if hasattr(sys.stdout,'reconfigure'): sys.stdout.reconfigure(encoding='utf-8',errors='replace')
if hasattr(sys.stderr,'reconfigure'): sys.stderr.reconfigure(encoding='utf-8',errors='replace')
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
from manarah_projects import save_version,list_versions,get_version,write_manifest,read_manifest,detect_missing_media,relink_media
from manarah_shorts import candidates,export_short
from manarah_stt import status as speech_status,install_speech
from manarah_mastering import measure_audio,mastering,encoder_inventory,transcode_hardware
from captions import read_srt,save_srt,retime,project_captions
from character_studio import animate_character,generate_character,validate_image
from storyboard import draft,produce
from manarah_workflow import template,preview,prepare,batch,from_script
from advanced import setup_engines,eleven_login,agy_login,eleven_cli_voice,neural,install,extended_inventory
from timeline_bridge import (
    migrate_to_v2,render_v2,extract_waveform,extract_thumbnails,generate_proxy,
    export_otio,import_otio,AUDIO_PLATFORM_PRESETS,
)
from motion_studio import (
    list_templates,hyperframes_create_project,hyperframes_list_projects,
    hyperframes_load_project,hyperframes_update_project,hyperframes_render_project,
    hyperframes_ai_generate,remotion_inspect,remotion_render_with_props,
)
from orchestrator import (
    AGENT_ROLES_12,provider_capabilities,run_12_agent_studio,list_agent_sessions,one_prompt_produce,
)
from intelligence_pro import (
    brand_kit_list,brand_kit_save,semantic_analyze_pro,
    analyze_reference_style,list_style_profiles,export_short_pro,
)
from pro_engines import (
    hardware_profile,engine_manager_status,set_custom_engine_path,measure_vmaf,
    master_audio_configurable,self_improve_quality_loop,vfx_process_pro,
    character_pro_save,character_pro_list,animate_character_pro,
)
from sfx_engine import (
    ensure_sfx_library,apply_auto_sound_design,
    register_sound_pack,list_sound_packs,browse_sound_library,
)
from opus_motion import (
    opus_status,opus_catalog,opus_suggest,opus_render_motion,opus_render_recipe,
)
from reels_engine import (
    VIRAL_REELS_TEMPLATES,VIRAL_TRANSITIONS,VIRAL_CAPTION_STYLES,
    build_viral_reels_html,assemble_viral_reel,
)

def progress(s): print(s,file=sys.stderr,flush=True)
@contextmanager
def db():
    with closing(sqlite3.connect(os.environ.get('MANARAH_DB',str(Path.home()/'.manarah-projects.sqlite')))) as connection, connection:
        connection.execute('CREATE TABLE IF NOT EXISTS projects (name TEXT PRIMARY KEY, data TEXT NOT NULL, updated REAL NOT NULL)')
        yield connection

from director_stock import candidates as director_stock_candidates
from executive_director import plan_raw as director_raw, plan_idea as director_idea, plan_blueprint as director_blueprint, execute as director_execute
from stock_providers import status as commercial_stock_status, search as commercial_stock_search, import_asset as commercial_stock_import
from manim_explainer import status as manim_status, render as manim_render
from scientific_review import review as scientific_review, review_batch as scientific_review_batch
from visual_stock import search as stock_search, download as stock_download
from visual_explainer import plan_project as visual_plan, render_scenes as visual_render

from creative_core import index_video,search_index,plan_edit,apply_edit,preferences,clear_index
from motion_compiler import starter as original_starter, plan as original_plan, render as original_render
from creative_preview import preview as creative_preview

def execute(op,d):
    if op=='conversational_reference':
        from conversational_director import reference
        return reference(d['path'],d.get('visual',False),d.get('approved',False))
    if op=='conversational_compare':
        from conversational_director import compare_variants
        return compare_variants(d['before'],d['after'],d['beforeScene'],d['afterScene'],d.get('visual',False),d.get('approved',False))
    if op=='conversational_clarify':
        from conversational_director import clarify
        return clarify(d['brief'],d['provider'],d['task'],d.get('approved',False))
    if op=='pipeline_preflight':
        from pipeline_preflight import inspect
        return inspect(d['plan'],d.get('voice',''),d.get('character'),d.get('autoDesign',False),d.get('qualityMode','off'),d.get('qualityCalls',0))
    if op=='performance_status':
        from adaptive_performance import policy
        return policy(d.get('mode','auto'))
    if op=='virtual_stage_preview':
        from virtual_stage import render
        return render(d['scene'],progress)
    if op=='director_art_direction':
        from art_direction import apply_plan
        return apply_plan(d['plan'],d['style'])
    if op=='ai_connection_doctor':
        from creative_execution import connection_doctor
        return connection_doctor(d['provider'],d.get('approved',False))
    if op=='design_cache_status':
        from creative_execution import cache_status
        return cache_status(d.get('clear') is True)
    if op=='production_finalize':
        from production_journal import finalize_checkpoint
        return finalize_checkpoint(d['runId'],d['project'],d['output'],progress)
    if op=='light_matte':
        from light_matte import isolate
        return isolate(d['source'],d['start'],d['end'],d['executable'],d['modelPath'],d.get('background','#102235'),progress)
    if op=='light_track':
        from light_tracking import track,layer_keys
        result=track(d['source'],d['start'],d['end'],d['roi'],progress)
        result['keyframes']=layer_keys(result['points'],result['duration'])
        return result
    if op in ('production_runs','production_recover'):
        from production_journal import list_runs,recover
        return list_runs() if op=='production_runs' else recover(d['runId'])
    if op=='render_cache_status':
        from render_cache import status
        return status(d.get('clear') is True)
    if op=='original_motion_starter':return original_starter(d['title'],d.get('points',[]),d['preset'],d['duration'])
    if op=='original_motion_plan':return original_plan(d['brief'],d['preset'],d['duration'],d.get('provider','local-deterministic'),d.get('model',''))
    if op=='original_motion_render':return original_render(d['scene'],progress)
    if op=='creative_index_clear':return clear_index()
    if op=='creative_index':return index_video(d['project'],d.get('model',''),d.get('therapy',True),progress)
    if op=='creative_search':return {'matches':search_index(d['index'],d['query'])}
    if op=='creative_plan':return plan_edit(d['project'],d['request'],d.get('provider','local-deterministic'),d.get('model',''),d.get('therapy',True),d.get('index'))
    if op=='creative_preview':return creative_preview(d['project'],d['plan'],d.get('model',''),progress)
    if op=='creative_apply':return apply_edit(d['project'],d['plan'],d.get('approved',False))
    if op=='creative_preferences':return preferences(d['projectId'],d.get('clear',False))
    if op=='director_stock_candidates':return director_stock_candidates(d['provider'],d['kind'],d['query'])
    if op=='director_plan_raw':return director_raw(d['project'],d.get('brief',''),d.get('provider','local-deterministic'),d.get('density',3),bool(d.get('trim')),bool(d.get('transcribe')),bool(d.get('therapy',True)),d.get('vision',''),progress,d.get('executable',''),d.get('reference',''))
    if op=='director_plan_idea':return director_idea(d['brief'],d.get('preset','landscape'),d.get('provider','local-deterministic'),progress)
    if op=='director_blueprint':return director_blueprint(d['blueprint'],d.get('preset','landscape'))
    if op in ('eleven_voice_library','eleven_voice_design','eleven_voice_save'):
        import sound_director as sd
        if op=='eleven_voice_library':return sd.account_voices(d.get('query',''))
        if op=='eleven_voice_save':return sd.save_voice(d['folder'],d['voiceId'],d['name'],d.get('approved',False))
        from motion_studio import motion_workspace_root
        import uuid
        stage=motion_workspace_root()/('voice-design-'+uuid.uuid4().hex);stage.mkdir(parents=True)
        return sd.design_voice(d['description'],d['previewText'],stage,d.get('approved',False))
    if op=='director_execute':
        from pipeline_preflight import inspect
        check=inspect(d['plan'],d.get('voice',''),d.get('character'),bool(d.get('executionOptions')),(d.get('qualityOptions') or {}).get('mode','off'),(d.get('qualityOptions') or {}).get('maxCalls',0))
        if not check['ready']:
            errors=check['issues']+[f"Scene {s['scene']}: "+', '.join(s['errors']) for s in check['scenes'] if s['errors']]
            raise ValueError('Production preflight failed: '+'; '.join(errors))
        return director_execute(d['plan'],d['output'],d.get('voice',''),bool(d.get('music')),bool(d.get('sfx')),bool(d.get('fullFrame')),d.get('encoder','libx264'),bool(d.get('science')),d.get('scienceProvider','local-deterministic'),progress,d.get('creativeModel',''),d.get('character'),d.get('soundOptions'),d.get('executionOptions'),d.get('qualityOptions'))
    if op=='commercial_stock_status':return commercial_stock_status()
    if op=='commercial_stock_search':return commercial_stock_search(d['provider'],d['kind'],d['query'])
    if op=='commercial_stock_import':return commercial_stock_import(d['provider'],d['kind'],d['query'],d['pageId'],d['start'],d['total'],progress)
    if op=='manim_status':return manim_status()
    if op=='manim_render':return manim_render(d['template'],d['title'],d.get('items',[]),d['start'],d['total'],d['seconds'],d['preset'],progress)
    if op=='scientific_review_batch':return scientific_review_batch(d['scenes'],d.get('provider','local-deterministic'),progress)
    if op=='scientific_review':return scientific_review(d['claim'],d['query'],d.get('provider','local-deterministic'))
    if op=='visual_stock_search':return stock_search(d['query'])
    if op=='visual_stock_import':return stock_download(d['pageId'],d['start'],d['total'],d.get('preset','landscape'),progress)
    if op=='visual_plan':return visual_plan(d['project'],d.get('subtitles'),d.get('density',3),d.get('provider','local-deterministic'),progress)
    if op=='visual_render':return visual_render(d['scenes'],d['total'],d.get('preset','landscape'),progress)
    if op=='probe':
        x=probe(d['path']);return {'duration':duration(x),'streams':x['streams']}
    # Universal Timeline Bridge v2 & OTIO
    if op=='render_v2':return render_v2(d['project'],d['output'],d.get('encoder','libx264'),progress)
    if op=='waveform':return extract_waveform(d['path'],int(d.get('bins',180)))
    if op=='thumbnails':return extract_thumbnails(d['path'],int(d.get('count',6)),int(d.get('width',144)))
    if op=='proxy_generate':return generate_proxy(d['source'],d['output'],int(d.get('height',360)),d.get('encoder','libx264'),progress)
    if op=='otio_export':return export_otio(d['project'],d['output'])
    if op=='otio_import':return import_otio(d['path'])
    if op=='project_missing_media':return detect_missing_media(d['project'])
    if op=='project_relink':return relink_media(d['project'],d['mapping'])
    # HyperFrames, Remotion & Motion Graphics Library
    if op=='motion_templates':return list_templates()
    if op=='hf_create':return hyperframes_create_project(d.get('name','Motion'),d.get('templateId','educational-explainer'),d.get('props'),d.get('duration'),d.get('preset','landscape'))
    if op=='hf_list':return hyperframes_list_projects()
    if op=='hf_load':return hyperframes_load_project(d['folder'])
    if op=='hf_update':return hyperframes_update_project(d['folder'],d.get('props'),d.get('html'),d.get('duration'),d.get('preset'))
    if op=='hf_render':return hyperframes_render_project(d['folder'],d['output'],progress)
    if op=='hf_ai_generate':return hyperframes_ai_generate(d['brief'],d.get('provider','codex'),d.get('model',''),d.get('preset','landscape'),float(d.get('duration',6.0)))
    if op=='remotion_inspect':return remotion_inspect(d['folder'])
    if op=='remotion_props_render':return remotion_render_with_props(d['folder'],d['entry'],d['composition'],d['output'],d.get('props'),progress)
    # AI Orchestrator, 12-Agent Studio & One-Prompt Video
    if op=='provider_caps':return provider_capabilities()
    if op=='agents_12_run':return run_12_agent_studio(d['brief'],d.get('provider','local-deterministic'),d.get('model',''),d.get('project'),bool(d.get('localOnly',False)),progress)
    if op=='agents_sessions':return list_agent_sessions()
    if op=='one_prompt_produce':return one_prompt_produce(d['blueprint'],d['output'],d.get('preset'),d.get('brandKit'),d.get('voice',''),progress)
    # Semantic Pro, Style Profiles, Brand Kits, Shorts Pro
    if op=='semantic_pro':return semantic_analyze_pro(d['project'],bool(d.get('therapySafe',True)),d.get('vision',''),bool(d.get('speech',False)),progress)
    if op=='style_analyze':return analyze_reference_style(d['path'],d.get('name',''),bool(d.get('save',True)))
    if op=='style_list':return list_style_profiles()
    if op=='brand_kit_list':return brand_kit_list()
    if op=='brand_kit_save':return brand_kit_save(d['kit'])
    if op=='shorts_export_pro':return export_short_pro(d['source'],d.get('subtitles'),d['start'],d['end'],d['output'],d.get('preset','portrait'),d.get('fit','cover'),float(d.get('focus',.5)),d.get('brandTitle',''),progress)
    # Hardware Profiler, Smart Engine Manager, VMAF, VFX Pro & Character Pro
    if op=='hardware_profile':return hardware_profile(bool(d.get('probeEncoders',True)),progress)
    if op=='engine_manager':return engine_manager_status()
    if op=='engine_custom_path':return set_custom_engine_path(d['engineId'],d.get('path',''))
    if op=='vmaf_measure':return measure_vmaf(d['distorted'],d['reference'])
    if op=='audio_master_pro':return master_audio_configurable(d['source'],d['output'],d.get('platformPreset','broadcast'),d.get('targetLufs'),d.get('truePeak'),d.get('lra'),progress)
    if op=='self_improve_quality':return self_improve_quality_loop(d['project'],d['output'],d.get('platformPreset','youtube'),int(d.get('maxRepairs',1)),d.get('encoder','libx264'),progress)
    if op=='vfx_pro':return vfx_process_pro(d['source'],d['output'],d['operation'],d.get('params'),progress)
    if op=='character_pro_save':return character_pro_save(d['profile'])
    if op=='character_pro_list':return character_pro_list()
    if op=='character_animate_pro':return animate_character_pro(d['reference'],d['expression'],d['audio'],d['output'],d.get('preset','landscape'),float(d.get('threshold',.035)),d.get('bgColor','#122031'),d.get('subtitle',''),progress)
    # Viral Reels Engine, SFX Library, 99Sounds Packs & Auto Sound Design
    if op=='sfx_catalog':return ensure_sfx_library()
    if op=='sfx_pack_register':return register_sound_pack(d['folder'],d.get('name'))
    if op=='sfx_pack_list':return list_sound_packs()
    if op=='sfx_browse':return browse_sound_library(d.get('query',''),d.get('category','all'),d.get('packId','all'),int(d.get('limit',120)))
    if op=='auto_sfx':return apply_auto_sound_design(d['source'],d.get('events',[]),d['output'],d.get('musicBed','ambient_reels_beat'),float(d.get('musicVolume',.14)),d.get('customSfxDir'),progress)
    # Opus Motion Library (617 Motions, 148 Styles, 97 Transitions, 33 Recipes)
    if op=='opus_status':return opus_status()
    if op=='opus_catalog':return opus_catalog(d.get('query',''),d.get('category','all'),int(d.get('limit',80)))
    if op=='opus_suggest':return opus_suggest(d.get('brief',''),int(d.get('limit',10)))
    if op=='opus_render':return opus_render_motion(d['motionId'],d['output'],d.get('props'),d.get('format','portrait'),d.get('frames'),int(d.get('fps',30)),d.get('style',''),progress)
    if op=='opus_recipe_render':return opus_render_recipe(d['recipeId'],d['output'],d.get('format','portrait'),d.get('style',''),d.get('overrides'),d.get('frames'),progress)
    if op=='viral_catalog':return {'templates':VIRAL_REELS_TEMPLATES,'transitions':VIRAL_TRANSITIONS,'captionStyles':VIRAL_CAPTION_STYLES}
    if op=='viral_scene_html':return {'html':build_viral_reels_html(d.get('templateId','reels-hook-punch'),d.get('props'),int(d.get('width',1080)),int(d.get('height',1920)),float(d.get('duration',4.0)))}
    if op=='viral_reel_assemble':return assemble_viral_reel(d['scenes'],d['output'],d.get('captions'),d.get('captionStyle','hormozi-gold'),d.get('transitions'),d.get('musicBed','ambient_reels_beat'),float(d.get('musicVolume',.14)),bool(d.get('autoSfx',True)),bool(d.get('filmGrain',True)),int(d.get('width',1080)),int(d.get('height',1920)),int(d.get('fps',30)),progress)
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
    if op=='agy_login': return agy_login()
    if op=='agy_test':
        from antigravity_agent import connection_test
        return connection_test()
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
    if op=='voice':
        output=eleven_voice(d['text'],d['voice'],d['output']) if os.environ.get('ELEVENLABS_API_KEY') else eleven_cli_voice(d['text'],d['voice'],d['output'])
        return {'output':str(output),'duration':duration(probe(output))}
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
    if '--mcp' in sys.argv:
        from studio_mcp_server import serve
        serve(execute)
        sys.exit(0)
    try:
        from adaptive_performance import scope
        payload=json.load(sys.stdin);data=payload.get('data',{})
        with scope(data.get('performanceMode','auto')):
            value=execute(payload['op'],data)
        print(json.dumps({'ok':True,'value':value},ensure_ascii=False))
    except Exception as e:
        print(json.dumps({'ok':False,'error':str(e)},ensure_ascii=False))
