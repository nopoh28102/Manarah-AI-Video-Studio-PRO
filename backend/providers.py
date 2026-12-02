"""Optional providers; no credentials stored by this application."""
import sys, json, os, re, subprocess, tempfile, urllib.request, urllib.error
from pathlib import Path
from engine import tool, validate

def plan_with(agent, project, brief):
    clips=validate(project)
    data=[{'index':i,'start':a,'end':b,'has_audio':audio} for i,(_,a,b,audio) in enumerate(clips)]
    prompt='Return only JSON {"clips":[{"index":0,"start":0,"end":1}],"notes":"..."}. Use only provided ranges. No file or tool operations. Do not invent visual details. User brief: '+brief+'\nClip metadata: '+json.dumps(data)
    if agent=='codex': args=[tool('codex'),'exec','--sandbox','read-only','--skip-git-repo-check','-']
    elif agent=='claude': args=[tool('claude'),'-p','--tools','','--output-format','text']
    else: raise ValueError('Unknown agent')
    env={k:v for k,v in os.environ.items() if k not in ('ELEVENLABS_API_KEY',)}
    with tempfile.TemporaryDirectory() as work:
        p=subprocess.run(args,input=prompt,encoding='utf-8',errors='replace',capture_output=True,cwd=work,env=env,timeout=300)
    if p.returncode: raise RuntimeError(p.stderr[-1500:] or 'Agent failed')
    text=p.stdout.strip(); match=re.search(r'\{[\s\S]*\}',text)
    if not match: raise ValueError('Agent did not return JSON')
    return json.loads(match.group())

def transcribe(path, output, model='small', language='ar'):
    if getattr(sys,'frozen',False) or os.environ.get('MANARAH_STT_RUNNER'):
        from manarah_stt import isolated_transcribe
        return isolated_transcribe(path,output,model,language)
    from faster_whisper import WhisperModel
    if model not in ('tiny','base','small','medium'): raise ValueError('Unsupported model')
    def stamp(t):
        ms=max(0,round(t*1000)); return f'{ms//3600000:02}:{ms//60000%60:02}:{ms//1000%60:02},{ms%1000:03}'
    segments,_=WhisperModel(model,device='cpu',compute_type='int8').transcribe(str(path),language=language or None,vad_filter=True)
    output=Path(output)
    if output.exists(): raise FileExistsError('Choose a new SRT path')
    text='\n'.join(f'{i}\n{stamp(s.start)} --> {stamp(s.end)}\n{s.text.strip()}\n' for i,s in enumerate(segments,1))
    with output.open('x',encoding='utf-8') as f: f.write(text)
    return str(output)

def eleven_voice(text, voice, output):
    key=os.environ.get('ELEVENLABS_API_KEY')
    if not key: raise RuntimeError('Set ELEVENLABS_API_KEY in your environment')
    if not re.fullmatch(r'[A-Za-z0-9_-]{1,80}',voice) or not 1<=len(text)<=5000: raise ValueError('Invalid voice ID or text length')
    output=Path(output)
    if output.exists(): raise FileExistsError('Choose a new output file')
    req=urllib.request.Request('https://api.elevenlabs.io/v1/text-to-speech/'+voice+'?output_format=mp3_44100_128',data=json.dumps({'text':text,'model_id':'eleven_multilingual_v2'}).encode(),headers={'xi-api-key':key,'Content-Type':'application/json','Accept':'audio/mpeg'})
    with urllib.request.urlopen(req,timeout=120) as response:
        if not response.headers.get('Content-Type','').startswith('audio/'): raise RuntimeError('Unexpected response')
        data=response.read(30_000_001)
    if not data or len(data)>30_000_000: raise RuntimeError('Unexpected audio size')
    with output.open('xb') as f: f.write(data)
    return str(output)
