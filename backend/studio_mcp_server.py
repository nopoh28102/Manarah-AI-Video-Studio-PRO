"""Local stdio MCP server: the IDE authors scenes, Manarah renders them.

No shell tool, arbitrary output paths, hidden LLM calls or automatic cloud spend. Paid audio requires config opt-in and per-render approval.
Jobs are bounded to one active render per server; keep the IDE connection open.
"""
import copy, json, math, os, re, subprocess, sys, threading, uuid
from pathlib import Path
from contextlib import redirect_stdout

PRESETS=['draft','landscape','portrait','square','uhd']
ROUTES=['original-motion','motion','manim-2d','manim-network','manim-orbit','opus-title']
PROTOCOLS={'2024-11-05','2025-03-26','2025-06-18','2025-11-25'}
def obj(properties,required=()):
    return {'type':'object','properties':properties,'required':list(required),'additionalProperties':False}
def s(description='',**kw):return {'type':'string','description':description,**kw}
def b():return {'type':'boolean'}
def number(lo,hi):return {'type':'number','minimum':lo,'maximum':hi}
SCENE=obj({'title':s(maxLength=80),'narration':s(maxLength=600),'seconds':number(2.5,15),
    'items':{'type':'array','maxItems':3,'items':s(maxLength=80)},
    'route':s(enum=ROUTES),'templateId':s(maxLength=80),'sfxPrompt':s(maxLength=500),
    'originalScene':{'type':'object','description':'Optional validated motion schema: version:1,name,preset,duration,background #RRGGBB,elements[1..24]. Each element kind text/rect/circle/line, color, width,height,fontSize, text if needed, keyframes 2..8 with t,x,y,scale,opacity. Normalized coordinates. No code.'}},('title','seconds'))
def tooldef(name,description,schema,read_only=False):
    return {'name':name,'description':description,'inputSchema':schema,'annotations':{'readOnlyHint':read_only,'destructiveHint':False,'openWorldHint':False}}
TOOLS=[
 tooldef('studio_status','Check local engine availability and output workspace; does not authenticate cloud accounts.',obj({}),True),
 tooldef('analyze_reference','Measure a reference placed by the user in the workspace references folder. Local-only, no video upload.',obj({'filename':s('Exact filename in references folder')},('filename',)),True),
 tooldef('plan_video','Author a complete storyboard from this IDE chat. Supply actual approved text, scene lengths and routes, optionally detailed originalScene designs. No other LLM invoked. Optional paid ElevenLabs audio requires user opt-in. Returns plan ID and local preflight.',obj({'title':s(maxLength=120),'preset':s(enum=PRESETS),'target_seconds':number(2.5,180),'scenes':{'type':'array','minItems':1,'maxItems':12,'items':SCENE},'music':b(),'sfx':b(),'voice_id':s(maxLength=80),'sound_mode':s(enum=['local','compose','video']),'sound_prompt':s(maxLength=500),'style':s(enum=['editorial','cinematic','clinical'])},('title','preset','scenes'))),
 tooldef('import_video','Analyze a source video that the user placed inside the workspace inputs folder. Returns source ID, duration, local shot/silence evidence. No model calls or uploads.',obj({'filename':s(),'therapy':b()},('filename',)),True),
 tooldef('plan_edit','Create a non-destructive edit using exact timeline commands based on source evidence. Commands: grade(style), aspect(preset), dialogue_cleanup(enabled), music_gain(value), text(text,start,duration), split(time), remove_range(start,end), layer_visibility(id,visible). Remove ranges only if user approves exact times and therapy is false. Overlays use output timeline seconds after cuts. No other AI called.',obj({'source_id':s(),'commands':{'type':'array','maxItems':12,'items':{'type':'object'}},'overlays':{'type':'array','maxItems':12,'items':{'type':'object','description':'title, start, seconds, optional items, route or originalScene. Uses edited timeline time.'}},'target_seconds':number(.2,900),'music':b(),'sfx':b(),'approve_cuts':b()},('source_id',))),
 tooldef('list_voices','List ElevenLabs voices only after account access approval and paid audio opt-in.',obj({'approved':b()},('approved',)),True),
 tooldef('start_render','Start actual rendering. Ask user approval; if paid audio is planned, explicitly ask about ElevenLabs credits and set approve_paid. Poll render_status.',obj({'plan_id':s(),'approved':b(),'approve_paid':b()},('plan_id','approved'))),
 tooldef('render_status','Get actual render progress and, only on success, MP4 and editable project paths. Keep IDE connected until complete.',obj({'job_id':s()},('job_id',)),True),
]
class Studio:
    def __init__(self,execute,root=None,launch=None):
        self.execute=execute
        self.root=Path(root or os.environ.get('MANARAH_MCP_ROOT',str(Path.home()/'Videos'/'Manarah-MCP'))).resolve()
        self.root.mkdir(parents=True,exist_ok=True)
        self.references=self.root/'references';self.references.mkdir(exist_ok=True)
        self.inputs=self.root/'inputs';self.inputs.mkdir(exist_ok=True)
        self.sources={}
        self.plans={};self.jobs={};self.lock=threading.Lock()
        self.allow_paid=os.environ.get('MANARAH_MCP_ALLOW_PAID')=='1'
        self.launch=launch or ([sys.executable] if getattr(sys,'frozen',False) else [sys.executable,str(Path(__file__).with_name('worker.py').resolve())])
    def call(self,name,a):
        if not isinstance(a,dict):raise ValueError('Expected object arguments')
        spec=next((t for t in TOOLS if t['name']==name),None)
        if not spec:raise ValueError('Unknown tool')
        schema=spec['inputSchema']
        if set(a)-set(schema['properties']) or any(k not in a for k in schema['required']):raise ValueError('Invalid tool arguments')
        if name=='studio_status':
            from engine import tool
            engines={}
            for k in ('ffmpeg','ffprobe','node','blender','hyperframes','codex','claude','agy','elevenlabs'):
                try:tool(k);engines[k]=True
                except Exception:engines[k]=False
            return {'workspace':str(self.root),'referenceFolder':str(self.references),'inputFolder':str(self.inputs),'enginesInstalled':engines,'cloudAccountsVerified':False,'paidAudio':self.allow_paid,'notes':'IDE supplies creative intelligence. No LLM is called by the MCP server.'}
        if name=='analyze_reference':
            filename=a['filename']
            if not isinstance(filename,str) or not filename or Path(filename).name!=filename or '/' in filename or '\\' in filename:raise ValueError('Use a filename only')
            p=(self.references/filename).resolve(strict=True)
            if p.parent!=self.references.resolve() or not p.is_file() or p.suffix.lower() not in ('.mp4','.mov','.mkv','.webm'):raise ValueError('Select a video inside references')
            if p.stat().st_size>500_000_000:raise ValueError('Reference exceeds 500 MB')
            return self.execute('conversational_reference',{'path':str(p),'visual':False,'approved':False})
        if name=='import_video':return self.import_video(a)
        if name=='plan_edit':return self.edit(a)
        if name=='list_voices':
            if not self.allow_paid or a.get('approved') is not True:raise PermissionError('Enable ElevenLabs in your MCP config and approve account access')
            from sound_director import account_voices
            return account_voices()
        if name=='plan_video':return self.plan(a)
        if name=='start_render':return self.start(a)
        if name=='render_status':
            with self.lock:
                j=self.jobs.get(a['job_id'])
                if not j:raise ValueError('Unknown job in this session')
                state=copy.deepcopy(j)
                if state['state']=='running':
                    log=self.root/('video-'+a['job_id'])/'render.log'
                    if log.is_file():
                        with log.open('rb') as stream:
                            stream.seek(max(0,log.stat().st_size-4096));lines=stream.read().decode('utf-8',errors='replace').splitlines()
                        if lines:state['progress']=lines[-1][:300]
                return state
        raise ValueError('Unknown tool')
    def import_video(self,a):
        from engine import probe,duration
        from timeline_bridge import migrate_to_v2
        filename=a['filename'];therapy=a.get('therapy',True)
        if type(therapy) is not bool or not isinstance(filename,str) or not filename or Path(filename).name!=filename or '/' in filename or '\\' in filename:raise ValueError('Use a filename in inputs')
        p=(self.inputs/filename).resolve(strict=True)
        if p.parent!=self.inputs.resolve() or not p.is_file() or p.suffix.lower() not in ('.mp4','.mov','.mkv','.webm'):raise ValueError('Source must be in inputs')
        info=probe(p);seconds=duration(info)
        if not any(x.get('codec_type')=='video' for x in info['streams']) or not .2<=seconds<=900:raise ValueError('Video section must be 0.2–900 seconds')
        project=migrate_to_v2({'clips':[{'path':str(p),'start':0,'end':seconds,'volume':1}],'layers':[],'preset':'landscape'})
        index=self.execute('creative_index',{'project':project,'therapy':therapy})
        sid=uuid.uuid4().hex
        if len(self.sources)>=10:self.sources.pop(next(iter(self.sources)))
        self.sources[sid]=(project,therapy,p.stat().st_size,p.stat().st_mtime_ns)
        return {'source_id':sid,'duration':seconds,'therapy':therapy,'evidence':index.get('entries',[])[:300],'evidenceTruncated':len(index.get('entries',[]))>300,'note':'Local shot/silence measurements, not a semantic transcript or frame understanding. No changes to source.'}
    def edit(self,a):
        from creative_core import simulate
        from timeline_bridge import timeline_total_duration
        from motion_compiler import validate
        sid=a['source_id']
        if not isinstance(sid,str) or sid not in self.sources:raise ValueError('Import the source first')
        source,therapy,size,mtime=self.sources[sid]
        stat=Path(source['clips'][0]['path']).stat()
        if (stat.st_size,stat.st_mtime_ns)!=(size,mtime):raise ValueError('Source changed; import again')
        commands=a.get('commands',[]);overlays=a.get('overlays',[])
        if not isinstance(commands,list) or len(commands)>12 or not isinstance(overlays,list) or len(overlays)>12:raise ValueError('Too many edits')
        if any(isinstance(c,dict) and c.get('op')=='remove_range' for c in commands) and (therapy or a.get('approve_cuts') is not True):raise PermissionError('Explicitly approve exact cuts; therapy timing remains protected')
        if any(type(a[k]) is not bool for k in ('music','sfx') if k in a):raise ValueError('Invalid audio selection')
        project=simulate(source,commands,therapy) if commands else copy.deepcopy(source)
        total=timeline_total_duration(project)
        target=a.get('target_seconds',total)
        if type(target) not in (int,float) or not math.isfinite(target) or abs(total-target)>.1:raise ValueError('Edited duration does not match requested target; adjust explicit cuts')
        scenes=[]
        for o in overlays:
            if not isinstance(o,dict) or set(o)-{'title','start','seconds','items','route','originalScene'}:raise ValueError('Invalid overlay')
            title=o.get('title');start=o.get('start');length=o.get('seconds');route=o.get('route','original-motion')
            if not isinstance(title,str) or not 1<=len(title.strip())<=80 or type(start) not in (int,float) or type(length) not in (int,float) or not math.isfinite(start) or not math.isfinite(length) or not 2<=length<=15 or not 0<=start<=total-length+.001 or route not in ROUTES:raise ValueError('Invalid overlay timing or route')
            items=o.get('items',[])
            if not isinstance(items,list) or len(items)>3 or any(not isinstance(i,str) or len(i)>80 for i in items):raise ValueError('Invalid overlay items')
            scene={'title':title,'start':start,'duration':length,'items':items,'route':route,'templateId':'educational-explainer','selected':True}
            if 'originalScene' in o:
                design=validate(o['originalScene'])
                if route!='original-motion' or design['preset']!=project['preset'] or abs(design['duration']-length)>.001:raise ValueError('Overlay design mismatch')
                scene['originalScene']=design
            scenes.append(scene)
        plan={'mode':'raw','project':project,'scenes':scenes,'therapy':therapy,'brief':'IDE-authored non-destructive edit','total':total}
        check=self.execute('pipeline_preflight',{'plan':plan,'qualityMode':'local','qualityCalls':0})
        pid=uuid.uuid4().hex
        if len(self.plans)>=20:self.plans.pop(next(iter(self.plans)))
        self.plans[pid]=(plan,a.get('music',False),a.get('sfx',False),'',{'mode':'local'},False,check['ready'],target)
        return {'plan_id':pid,'preflight':check,'commands':commands,'scenes':scenes,'beforeDuration':timeline_total_duration(source),'afterDuration':total,'targetSeconds':target,'requiresApproval':True}
    def plan(self,a):
        from motion_compiler import validate
        title=a['title'];preset=a['preset'];scenes=a['scenes']
        if not isinstance(title,str) or not 1<=len(title.strip())<=120 or preset not in PRESETS or not isinstance(scenes,list) or not 1<=len(scenes)<=12:raise ValueError('Invalid storyboard')
        if any(type(a[k]) is not bool for k in ('music','sfx') if k in a):raise ValueError('Invalid audio options')
        style=a.get('style','editorial')
        if style not in ('editorial','cinematic','clinical'):raise ValueError('Invalid style')
        clean=[]
        for x in scenes:
            if not isinstance(x,dict) or set(x)-set(SCENE['properties']) or not isinstance(x.get('title'),str) or not 1<=len(x['title'].strip())<=80:raise ValueError('Invalid scene')
            d=x.get('seconds');route=x.get('route','original-motion')
            if type(d) not in (int,float) or not math.isfinite(d) or not 2.5<=d<=15 or route not in ROUTES:raise ValueError('Invalid scene timing or route')
            for k,maxlen in [('narration',600),('templateId',80),('sfxPrompt',500)]:
                if k in x and (not isinstance(x[k],str) or len(x[k])>maxlen):raise ValueError('Invalid scene '+k)
            items=x.get('items',[])
            if not isinstance(items,list) or len(items)>3 or any(not isinstance(i,str) or len(i)>80 for i in items):raise ValueError('Invalid scene items')
            clean.append({**x,'route':route,'items':items})
        plan=self.execute('director_blueprint',{'blueprint':{'title':title,'scenes':clean},'preset':preset})
        for src,dst in zip(clean,plan['scenes']):
            dst['route']=src['route']
            if dst['route']=='original-motion':
                if 'originalScene' in src:
                    design=validate(src['originalScene'])
                    if design['preset']!=preset or abs(design['duration']-dst['duration'])>.001:raise ValueError('Design must match scene preset and duration')
                    dst['originalScene']=design
                else:dst['artStyle']=style
            elif 'originalScene' in src:raise ValueError('Custom design requires original-motion route')
        planned=sum(x['duration'] for x in plan['scenes'])
        target=a.get('target_seconds',planned)
        if type(target) not in (int,float) or not math.isfinite(target) or not 2.5<=target<=180 or abs(planned-target)>.01:raise ValueError('Scene durations must sum to target_seconds (max 180)')
        voice=a.get('voice_id','');mode=a.get('sound_mode','local');prompt=a.get('sound_prompt','')
        if not isinstance(voice,str) or (voice and not re.fullmatch(r'[A-Za-z0-9_-]{1,80}',voice)) or mode not in ('local','compose','video') or not isinstance(prompt,str) or len(prompt)>500:raise ValueError('Invalid sound selection')
        paid=bool(voice or mode!='local')
        if paid and not self.allow_paid:raise PermissionError('Paid audio disabled; set MANARAH_MCP_ALLOW_PAID=1 yourself and reconnect')
        if mode!='local' and not(a.get('music') or a.get('sfx')):raise ValueError('Enable music or effects')
        if mode=='video' and not a.get('music'):raise ValueError('Video-to-music requires music')
        sound={'mode':mode,'prompt':prompt,'maxEffects':4,'approved':paid}
        check=self.execute('pipeline_preflight',{'plan':plan,'voice':voice,'qualityMode':'local','qualityCalls':0})
        pid=uuid.uuid4().hex
        if len(self.plans)>=20:self.plans.pop(next(iter(self.plans)))
        self.plans[pid]=(plan,a.get('music',False),a.get('sfx',False),voice,sound,paid,check['ready'],target)
        return {'plan_id':pid,'preflight':check,'scenes':plan['scenes'],'preset':preset,'targetSeconds':target,'audio':{'voiceId':voice,'soundMode':mode,'maxEffects':4,'requiresPaidApproval':paid,'note':'Narration without a voice ID becomes captions.'},'requiresApproval':True}
    def start(self,a):
        if a.get('approved') is not True:raise PermissionError('User must approve render')
        pid=a['plan_id']
        if not isinstance(pid,str) or pid not in self.plans:raise ValueError('Unknown plan')
        with self.lock:
            if any(j['state']=='running' for j in self.jobs.values()):raise RuntimeError('One render at a time')
            if len(self.jobs)>=30:self.jobs.pop(next(iter(self.jobs)))
            plan,music,sfx,voice,sound,paid,ready,target=copy.deepcopy(self.plans[pid])
            if not ready:raise ValueError('Plan failed preflight; revise before rendering')
            if paid and (not self.allow_paid or a.get('approve_paid') is not True):raise PermissionError('Explicit approval of ElevenLabs credit use required')
            jid=uuid.uuid4().hex;folder=self.root/('video-'+jid);folder.mkdir()
            self.jobs[jid]={'job_id':jid,'state':'running','progress':'Starting local render'}
            threading.Thread(target=self.render,args=(jid,folder,plan,music,sfx,voice,sound,target),daemon=True).start()
            return copy.deepcopy(self.jobs[jid])
    def render(self,jid,folder,plan,music,sfx,voice,sound,target):
        def update(**values):
            with self.lock:self.jobs[jid].update(values)
        try:
            request={'op':'director_execute','data':{'plan':plan,'output':str(folder/'video.mp4'),'fullFrame':plan['mode']=='idea','music':music,'sfx':sfx,'voice':voice,'soundOptions':sound,'encoder':'libx264','performanceMode':'auto','qualityOptions':{'mode':'local','maxScenes':2,'maxCalls':0,'approved':True}}}
            env={k:v for k,v in os.environ.items() if k.upper() not in ('ELEVENLABS_API_KEY','PEXELS_API_KEY','PIXABAY_API_KEY')}
            env['PYTHONUTF8']='1'
            with (folder/'render.log').open('w',encoding='utf-8') as log:
                process=subprocess.Popen(self.launch,stdin=subprocess.PIPE,stdout=subprocess.PIPE,stderr=log,text=True,encoding='utf-8',env=env)
                try:out,_=process.communicate(json.dumps(request,ensure_ascii=False),timeout=3600)
                except subprocess.TimeoutExpired:process.kill();process.communicate();raise RuntimeError('Render exceeded one hour')
            reply=json.loads(out)
            if process.returncode or not reply.get('ok'):raise RuntimeError(str(reply.get('error','Worker failed'))[:500])
            result=reply['value'];output=folder/'video.mp4'
            if not output.is_file() or not result.get('project') or not result.get('review',{}).get('decoded'):raise RuntimeError('Missing verified video or editable project')
            project=folder/'project.json';project.write_text(json.dumps(result['project'],ensure_ascii=False,indent=2),encoding='utf-8')
            saved=None
            if os.environ.get('MANARAH_DB'):
                try:
                    saved='MCP '+jid[:12]
                    self.execute('project_save',{'name':saved,'project':result['project']})
                except Exception:saved=None
            actual=result.get('duration')
            matches=isinstance(actual,(int,float)) and abs(actual-target)<=.2
            update(state='completed',progress='Decoded render completed' if matches else 'Decoded draft; duration differs from target',output=str(output),project=str(project),studioProjectName=saved,duration=actual,targetSeconds=target,durationMatches=matches,quality=result.get('creativeQuality'),review=result.get('review'))
        except Exception as e:update(state='failed',progress='Render failed',error=str(e)[:500],log=str(folder/'render.log'))
def serve(execute):
    out=sys.stdout
    # Keep stdout exclusively for JSON-RPC; renderer logs go to stderr or render.log.
    with redirect_stdout(sys.stderr):
        studio=Studio(execute);initialized=False
        for line in sys.stdin:
            ident=None
            try:
                if len(line)>250_000:raise ValueError('Request too large')
                req=json.loads(line)
                if not isinstance(req,dict) or req.get('jsonrpc')!='2.0':raise ValueError('Invalid JSON-RPC')
                ident=req.get('id')
                method=req.get('method');params=req.get('params') or {}
                if 'id' not in req:continue
                if method=='initialize':
                    requested=params.get('protocolVersion')
                    result={'protocolVersion':requested if requested in PROTOCOLS else '2025-11-25','capabilities':{'tools':{}},'serverInfo':{'name':'manarah-studio','version':'4.0.0-rc.1'},'instructions':'You are the sole creative model. Use import_video and plan_edit for source footage, plan_video for original productions. Supply target_seconds. Ask for approval before start_render; poll render_status until completed and check durationMatches. Never invoke a second model.'}
                    initialized=True
                elif method=='ping':result={}
                elif not initialized:raise ValueError('Initialize first')
                elif method=='tools/list':result={'tools':TOOLS}
                elif method=='tools/call':
                    try:
                        data=studio.call(params['name'],params.get('arguments',{}))
                        result={'content':[{'type':'text','text':json.dumps(data,ensure_ascii=False)}]}
                    except Exception as exc:result={'isError':True,'content':[{'type':'text','text':str(exc)[:800]}]}
                else:
                    out.write(json.dumps({'jsonrpc':'2.0','id':ident,'error':{'code':-32601,'message':'Method not found'}})+'\n');out.flush();continue
                response={'jsonrpc':'2.0','id':ident,'result':result}
            except Exception as exc:response={'jsonrpc':'2.0','id':ident,'error':{'code':-32602,'message':str(exc)[:400]}}
            out.write(json.dumps(response,ensure_ascii=False)+'\n');out.flush()
