"""Official ElevenLabs CLI sound design. Explicit billing consent, no silent retry or fallback."""
import copy
import json
import base64
import math
import os
import re
import shutil
import subprocess
import tempfile
import uuid
import zipfile
from pathlib import Path
from engine import tool, probe, duration, ff
from timeline_bridge import timeline_total_duration, render_v2

MAX_BYTES=200_000_000
PROMPTS={
    'pop_soft':'Subtle soft UI pop, rounded and gentle, no music or speech.',
    'whoosh_fast':'Short polished airy transition whoosh, soft tail, no music or voice.',
    'ding_highlight':'Gentle clear highlight chime, single soft note with short decay, no voice.',
}
def bounded_text(value,limit=1000):
    if not isinstance(value,str):raise ValueError('Expected sound description')
    return ' '.join(value.split())[:limit]

def command(args,timeout=600):
    # Do not expose account details, signed URLs, or raw CLI diagnostics in job logs.
    env={k:v for k,v in os.environ.items() if k.upper() not in ('PIXABAY_API_KEY','PEXELS_API_KEY','OPENAI_API_KEY','ANTHROPIC_API_KEY','GEMINI_API_KEY','GOOGLE_API_KEY')}
    try:
        p=subprocess.run([tool('elevenlabs'),*args],stdin=subprocess.DEVNULL,capture_output=True,encoding='utf-8',errors='replace',env=env,timeout=timeout)
    except subprocess.TimeoutExpired:raise RuntimeError('ElevenLabs timed out; check account history before retrying to avoid duplicate charges.') from None
    if p.returncode:
        raise RuntimeError('ElevenLabs request failed. Check CLI version, authentication, plan, quota and account history; no automatic retry.') from None
    return p.stdout if '--help' not in args else p.stdout+p.stderr

def require_flags(group,flags):
    help_text=command([*group,'--help'],timeout=20)
    if any(not re.search(r'(?<![\w-])'+re.escape(flag)+r'(?![\w-])',help_text) for flag in flags):
        raise RuntimeError('Installed ElevenLabs CLI does not expose required command options; update from the official release.')

def settings(raw):
    if raw is None:return {'mode':'local'}
    if not isinstance(raw,dict):raise ValueError('Invalid sound options')
    mode=raw.get('mode','local')
    if mode not in ('local','compose','video'):raise ValueError('Invalid sound mode')
    if mode!='local' and raw.get('approved') is not True:raise PermissionError('Explicit ElevenLabs generation approval required')
    max_effects=raw.get('maxEffects',6)
    if type(max_effects) is not int or not 0<=max_effects<=12:raise ValueError('Effect budget must be 0–12')
    ref=raw.get('reference','')
    if not isinstance(ref,str) or (ref and mode!='video'):raise ValueError('Reference audio requires video mode')
    return {'mode':mode,'reference':ref,'prompt':bounded_text(raw.get('prompt','')),'maxEffects':max_effects,
        'musicVolume':number(raw.get('musicVolume',.10),0,.30),
        'sfxVolume':number(raw.get('sfxVolume',.16),0,.45)}

def number(v,lo,hi):
    if isinstance(v,bool) or not isinstance(v,(int,float)) or not math.isfinite(v) or not lo<=v<=hi:raise ValueError('Invalid sound level or duration')
    return float(v)

def validate_audio(path):
    path=Path(path)
    if not path.is_file() or not 0<path.stat().st_size<=MAX_BYTES:raise RuntimeError('Missing or oversized generated audio')
    info=probe(path)
    if not any(s.get('codec_type')=='audio' for s in info.get('streams',[])):raise RuntimeError('Generated file has no audio')
    if any(s.get('codec_type')=='video' and not s.get('disposition',{}).get('attached_pic') for s in info['streams']):
        raise RuntimeError('Expected audio-only output')
    return duration(info)

def normalized_audio(src,target,seconds=None,loop=False):
    d=validate_audio(src)
    if seconds is not None:
        seconds=number(seconds,.1,600)
        if not loop and abs(d-seconds)>.75:raise RuntimeError('Generated soundtrack is not aligned with the edited timeline')
    args=(['-stream_loop','-1'] if loop else [])+['-i',str(src),'-map','0:a:0','-vn']
    if seconds is not None:
        args+=['-af','apad','-t',str(seconds)]
    ff([*args,'-c:a','pcm_s16le','-ar','48000','-ac','2',str(target)])
    return validate_audio(target)

def music_prompt(brief,custom):
    # Derive a broad style locally rather than sending a potentially private script.
    text=str(brief).casefold()
    if re.search(r'إعلان|تسويق|commercial|advert|promo',text):style='Polished uplifting commercial, modern pulse and confident gentle build.'
    elif re.search(r'طبي|علاج|تخاطب|medical|therapy|clinical',text):style='Calm restrained documentary, soft piano and warm ambient texture, no dramatic alarms.'
    elif re.search(r'أطفال|طفل|child|kids',text):style='Light playful acoustic instruments, friendly and subtle, never overwhelming dialogue.'
    elif re.search(r'سينمائي|documentary|cinematic|وثائقي',text):style='Cinematic documentary with a restrained evolving instrumental arc.'
    else:style='Warm modern educational atmosphere, gentle piano, subtle textures.'
    return ('Original instrumental underscore; no vocals, spoken words or lyrics. Keep a restrained dynamic range, '
      'leave space for narration, natural transitions and a clean ending. '+(custom or style))[:1800]

def compose(stage,seconds,prompt):
    out=stage/'eleven-music.mp3'
    command(['music','compose','--json',json.dumps({'prompt':prompt,'music_length_ms':max(3000,round(seconds*1000)),'model_id':'music_v2_5','force_instrumental':True},ensure_ascii=False),'--output-format','mp3_44100_128','--output',str(out)])
    target=stage/'music-ai.wav'
    normalized_audio(out,target,seconds,loop=True)
    return target

def sound_effect(stage,prompt,seconds):
    out=stage/('sfx-'+uuid.uuid4().hex+'.mp3')
    command(['text-to-sound-effects','convert','--json',json.dumps({'text':bounded_text(prompt,500),'duration_seconds':seconds,'model_id':'eleven_text_to_sound_v3'},ensure_ascii=False),'--output-format','mp3_44100_128','--output',str(out)])
    validate_audio(out)
    return out

def safe_tracks(archive,stage,seconds):
    if Path(archive).stat().st_size>MAX_BYTES:raise RuntimeError('Soundtrack archive exceeds size limit')
    with zipfile.ZipFile(archive) as z:
        members=z.infolist()
        if len(members)>16 or sum(i.file_size for i in members)>MAX_BYTES:raise RuntimeError('Unexpected soundtrack archive size')
        named={}
        # Copy only known basenames to our own names; never extract archive paths.
        for i in members:
            name=i.filename.replace('\\','/').split('/')[-1].lower()
            if i.is_dir():continue
            if name not in ('music.mp3','sfx.mp3','music.wav','sfx.wav'):continue
            role=name.split('.')[0]
            if role in named:raise RuntimeError('Duplicate soundtrack stem')
            target=stage/('received-'+name)
            with z.open(i) as src,target.open('xb') as dst:shutil.copyfileobj(src,dst)
            named[role]=target
    if set(named)!= {'music','sfx'}:raise RuntimeError('Separate music/SFX stems were not returned by ElevenLabs')
    result={}
    for role,src in named.items():
        dst=stage/(role+'-ai.wav')
        normalized_audio(src,dst,seconds)
        result[role]=dst
    return result

def video_score(project,stage,prompt,add_sfx,progress,reference=''):
    seconds=timeline_total_duration(project)
    number(seconds,3,599)
    # Render the actual edited picture including motion and titles, then remove ALL audio
    # before upload. This prevents source dialogue from being uploaded to this endpoint.
    silent=copy.deepcopy(project)
    silent.pop('music',None)
    silent['layers']=[l for l in silent.get('layers',[]) if l.get('kind')!='audio']
    for c in silent['clips']:c['volume']=0
    silent['audioMaster']['ducking']=False
    preview=stage/'sound-preview.mp4'; upload=stage/'sound-reference.mp4'
    progress('Sound Director: render a silent picture reference')
    render_v2(silent,preview,'libx264',progress)
    ff(['-i',str(preview),'-map','0:v:0','-an','-vf','scale=640:640:force_original_aspect_ratio=decrease:force_divisible_by=2,fps=24','-c:v','libx264','-preset','fast','-crf','27','-maxrate','1800k','-bufsize','3600k','-pix_fmt','yuv420p','-movflags','+faststart',str(upload)])
    if reference:
        # Never use the original source dialogue. Only the specifically selected authorized audio.
        validate_audio(reference)
        ref_video=stage/'sound-reference-with-music.mp4'
        ff(['-i',str(upload),'-stream_loop','-1','-i',str(Path(reference).resolve(strict=True)),'-map','0:v:0','-map','1:a:0','-c:v','copy','-c:a','aac','-b:a','128k','-t',str(seconds),'-movflags','+faststart',str(ref_video)])
        upload=ref_video
    actual=duration(probe(upload))
    if not 3<=actual<=600 or abs(actual-seconds)>.35 or upload.stat().st_size>MAX_BYTES:
        raise RuntimeError('Picture reference does not meet ElevenLabs duration, size or synchronization limits')
    out=stage/('eleven-stems.zip' if add_sfx else 'eleven-score.mp3')
    command(['music','video-to-music','--videos',str(upload),'--description',prompt,'--model-id','music_v2_5',
      '--add-sfx',str(add_sfx).lower(),'--separate-tracks',str(add_sfx).lower(),'--use-audio-as-reference',str(bool(reference)).lower(),
      '--output-format','mp3_44100_128','--output',str(out)],timeout=900)
    if add_sfx:return safe_tracks(out,stage,seconds)
    dst=stage/'music-ai.wav';normalized_audio(out,dst,seconds)
    return {'music':dst}

def preflight(project,opts,music,sfx):
    if opts['mode']=='local' or not (music or sfx):return
    if music and project.get('music'):raise ValueError('Remove existing background music before generating a new score')
    if opts['mode']=='video':
        if not music:raise ValueError('Video-to-Music requires music enabled; select compose mode for SFX only')
        require_flags(['music','video-to-music'],['--videos','--description','--model-id','--add-sfx','--separate-tracks','--use-audio-as-reference','--output-format','--output'])
    else:
        if music:require_flags(['music','compose'],['--json','--output-format','--output'])
        if sfx:require_flags(['text-to-sound-effects','convert'],['--json','--output-format','--output'])

def add_track(project,role):
    tid='trk-ai-'+role
    if not any(t.get('id')==tid for t in project['tracks']):
        project['tracks'].append({'id':tid,'kind':'audio','name':'AI '+role.upper(),'order':len(project['tracks']),
            'muted':False,'solo':False,'locked':False,'visible':True,'volume':1.0,'pan':0.0})
    return tid

def add_effect(project,path,start,seconds,volume,label='AI Sound Effects'):
    project['layers'].append({'id':'ai-sfx-'+uuid.uuid4().hex,'kind':'audio','trackId':add_track(project,'sfx'),
      'label':label,'path':str(path),'start':start,'duration':seconds,'volume':volume})

def apply(project,stage,opts,music,sfx,events,brief,progress=lambda s:None):
    total=number(timeline_total_duration(project),.1,600)
    mode=opts['mode']
    prompt=music_prompt(brief,opts['prompt'])
    report={'provider':'elevenlabs','mode':mode,'music':False,'effects':0}
    if mode=='video':
        tracks=video_score(project,stage,prompt,sfx,progress,opts.get('reference',''))
        project['music']=str(tracks['music']);report['music']=True
        if sfx:
            add_effect(project,tracks['sfx'],0,total,opts['sfxVolume'],'AI synchronized SFX stem')
            report['effects']=1
    else:
        if music:
            progress('Sound Director: compose instrumental music')
            project['music']=str(compose(stage,total,prompt));report['music']=True
        if sfx:
            chosen=[e for e in events if 0<=e[0]<total-.5][:opts['maxEffects']]
            cache={}
            for ev in chosen:
                start,kind,vol=ev[:3]
                description=bounded_text(ev[3],500) if len(ev)>3 and ev[3] else PROMPTS.get(kind,PROMPTS['pop_soft'])
                seconds=1.0 if kind=='whoosh_fast' else .6
                key=(description,seconds)
                if key not in cache:
                    progress('Sound Director: generate scene sound effect')
                    cache[key]=sound_effect(stage,description,seconds)
                path=cache[key]
                add_effect(project,path,start,min(validate_audio(path),total-start),min(opts['sfxVolume'],vol*1.5))
                report['effects']+=1
            report['generatedEffectFiles']=len(cache)
    if music:
        project['music_volume']=opts['musicVolume']
        project['audioMaster']['ducking']=True
    return report


def voice_id(value):
    if not isinstance(value,str) or not re.fullmatch(r'[A-Za-z0-9_-]{1,100}',value):raise ValueError('Invalid ElevenLabs voice ID')
    return value

def account_voices(query=''):
    args=['voices','search','--page-size','50','--format','json']
    query=bounded_text(query,100)
    if query:args+=['--search',query]
    data=json.loads(command(args,timeout=60))
    if not isinstance(data,dict) or not isinstance(data.get('voices'),list):raise RuntimeError('Unexpected voice library response')
    rows=[]
    for v in data['voices'][:50]:
        try:rows.append({'id':voice_id(v.get('voice_id')),'name':bounded_text(v.get('name') or '',100),'category':bounded_text(v.get('category') or '',40)})
        except (ValueError,AttributeError):continue
    return {'voices':rows,'hasMore':bool(data.get('has_more'))}

def design_voice(description,preview_text,stage,approved=False):
    if approved is not True:raise PermissionError('Approve voice preview generation and credit use first')
    desc=bounded_text(description,1000); sample=bounded_text(preview_text,1000)
    if len(desc)<20 or len(sample)<100:raise ValueError('Voice description needs 20 characters and preview script needs 100 characters')
    require_flags(['text-to-voice','design'],['--json','--output-format'])
    data=json.loads(command(['text-to-voice','design','--json',json.dumps({'voice_description':desc,'text':sample,'model_id':'eleven_ttv_v3','stream_previews':False},ensure_ascii=False),'--output-format','mp3_44100_128','--format','json']))
    rows=data.get('previews',[])
    if not isinstance(rows,list) or not 1<=len(rows)<=3:raise RuntimeError('Unexpected voice previews')
    result=[]
    for i,v in enumerate(rows):
        ident=voice_id(v.get('generated_voice_id'));encoded=v.get('audio_base_64')
        if not isinstance(encoded,str) or len(encoded)>12_000_000:raise RuntimeError('Voice preview missing or too large')
        raw=base64.b64decode(encoded,validate=True)
        path=stage/f'preview-{i+1}.mp3';path.write_bytes(raw)
        d=validate_audio(path)
        result.append({'id':ident,'output':str(path),'duration':d})
    # Save only identifiers and description, not secrets. Save operation must refer to this managed job.
    (stage/'voice-design.json').write_text(json.dumps({'ids':[v['id'] for v in result],'description':desc},ensure_ascii=False),encoding='utf-8')
    return {'previews':result,'folder':str(stage)}

def save_voice(folder,ident,name,approved=False):
    if approved is not True:raise PermissionError('Explicitly approve creating an account voice')
    from motion_studio import motion_workspace_root
    folder=Path(folder).resolve(strict=True);root=motion_workspace_root().resolve()
    if folder.parent!=root or not folder.name.startswith('voice-design-'):raise ValueError('Select a managed voice design')
    manifest=json.loads((folder/'voice-design.json').read_text(encoding='utf-8'))
    ident=voice_id(ident);name=bounded_text(name,100)
    if not name or ident not in manifest['ids']:raise ValueError('Select a generated preview and name')
    data=json.loads(command(['text-to-voice','create','--json',json.dumps({'generated_voice_id':ident,'voice_name':name,'voice_description':manifest['description']},ensure_ascii=False),'--format','json']))
    return {'id':voice_id(data.get('voice_id')),'name':bounded_text(data.get('name') or name,100)}
