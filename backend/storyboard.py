"""Reviewable storyboard and deterministic/generative production pipeline."""
import copy,json,math,os,re,subprocess,tempfile
from pathlib import Path
from engine import tool,probe,duration,PRESETS
from motion import create_motion
from production import comfy_generate,new_output
from providers import eleven_voice
from advanced import eleven_cli_voice
from intelligence import render_review

def validate_story(story):
    if not isinstance(story,list) or not 1<=len(story)<=12:raise ValueError('Storyboard must contain 1–12 scenes')
    out=[]
    for scene in story:
        if not isinstance(scene,dict):raise ValueError('Invalid scene')
        title=str(scene.get('title','')).strip();prompt=str(scene.get('prompt','')).strip();voice=str(scene.get('narration','')).strip()
        seconds=float(scene.get('seconds',4))
        if not 1<=len(title)<=100 or len(prompt)>2000 or len(voice)>1000 or not math.isfinite(seconds) or not 2<=seconds<=12:raise ValueError('Invalid scene title, prompt, narration or duration')
        out.append(dict(title=title,prompt=prompt,narration=voice,seconds=seconds))
    return out

def draft(brief,agent):
    if not 1<=len(brief.strip())<=8000:raise ValueError('Enter a brief of 1–8000 characters')
    prompt='Create a concise Arabic-first video storyboard matching the user brief. Return ONLY a JSON array, 1–12 objects with title (max 100 chars), prompt (visual shot description max 2000 chars), narration (max 1000 chars), seconds (2 to 12). Keep each scene narration short enough for the duration. Do not use tools or access files. Brief:\n'+brief
    if agent=='codex':args=[tool('codex'),'exec','--sandbox','read-only','--skip-git-repo-check','-']
    elif agent=='claude':args=[tool('claude'),'-p','--tools','','--output-format','text']
    else:raise ValueError('Invalid agent')
    with tempfile.TemporaryDirectory() as d:
        p=subprocess.run(args,input=prompt,encoding='utf-8',errors='replace',capture_output=True,cwd=d,timeout=300,env={k:v for k,v in os.environ.items() if k!='ELEVENLABS_API_KEY'})
    if p.returncode:raise RuntimeError(p.stderr[-1000:] or 'Storyboard agent failed')
    raw=p.stdout.strip()
    # Accept a standalone fenced JSON block, never arbitrary embedded commands.
    raw=re.sub(r'^' + '\x60'*3 + r'(?:json)?\s*|\s*' + '\x60'*3 + r'$','',raw)
    start=raw.find('[');end=raw.rfind(']')
    if start<0 or end<start:raise ValueError('Agent returned no storyboard JSON')
    return validate_story(json.loads(raw[start:end+1]))

def graph_with_prompt(graph,prompt):
    # Exact string token, not code/string interpolation or arbitrary node edits.
    count=0
    def walk(v):
        nonlocal count
        if isinstance(v,dict):return {k:walk(x) for k,x in v.items()}
        if isinstance(v,list):return [walk(x) for x in v]
        if v=='__MANARAH_PROMPT__':
            count+=1;return prompt
        return v
    result=walk(graph)
    if count<1:raise ValueError('ComfyUI API graph needs an exact __MANARAH_PROMPT__ string in a text input')
    return result

def produce(story,output,preset='landscape',visual='motion',workflow=None,voice='',progress=lambda s:None):
    scenes=validate_story(story);out=new_output(output)
    if preset not in ('landscape','portrait','square','uhd','draft'):raise ValueError('Invalid preset')
    if visual not in ('motion','comfy'):raise ValueError('Unknown visual engine')
    graph=json.loads(Path(workflow).read_text(encoding='utf-8')) if visual=='comfy' and workflow else None
    if visual=='comfy':
        if not graph:raise ValueError('Select a trusted ComfyUI API graph')
        for scene in scenes:graph_with_prompt(graph,scene['prompt'])
    if voice and not re.fullmatch(r'[A-Za-z0-9_-]{1,80}',voice):raise ValueError('Invalid voice ID')
    # All scene files remain temporary; final file alone is committed after rendering.
    with tempfile.TemporaryDirectory(dir=out.parent,prefix='story-') as tmp:
        root=Path(tmp);clips=[];layers=[];timeline=0
        for i,scene in enumerate(scenes):
            progress(f'Producing scene {i+1}/{len(scenes)}')
            length=scene['seconds'];media=root/f'scene{i}.mp4'
            if voice and scene['narration']:
                audio=root/f'voice{i}.mp3'
                (eleven_voice if os.environ.get('ELEVENLABS_API_KEY') else eleven_cli_voice)(scene['narration'],voice,audio)
                ad=duration(probe(audio))
                if ad>12:raise ValueError(f'Scene {i+1} narration exceeds 12 seconds; shorten script')
                length=max(length,ad+.1)
                length=min(length,12)
                layers.append({'kind':'audio','path':str(audio),'start':timeline,'duration':min(ad,length),'volume':.85})
            if visual=='motion':
                create_motion([scene['title']],media,preset,length)
            else:
                graphfile=root/f'graph{i}.json';graphfile.write_text(json.dumps(graph_with_prompt(graph,scene['prompt']),ensure_ascii=False),encoding='utf-8')
                comfy_generate(graphfile,media,progress=progress)
                if duration(probe(media))<length-.02:raise ValueError(f'Generated scene {i+1} is too short; adjust graph duration or storyboard')
            actual=duration(probe(media));length=min(length,actual)
            clips.append({'path':str(media),'start':0,'end':length});timeline+=length
        project={'clips':clips,'layers':layers,'preset':preset,'title':'','grade':False,'clean_audio':False}
        report=render_review(project,out,progress)
        return {**report,'scene_count':len(scenes),'visual_engine':visual,'narration':bool(voice)}
