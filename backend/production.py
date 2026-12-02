"""Production adapters: installed external engines, local ComfyUI, technical QC.
No automatic package installs, model downloads, cloud spending or credential extraction."""
import json, math, os, re, shutil, subprocess, tempfile, time, urllib.request, urllib.parse
from pathlib import Path
from engine import tool, ff, probe, duration, video_info, run

def new_output(path):
    p=Path(path).resolve()
    if p.suffix.lower()!='.mp4': raise ValueError('Choose MP4 output')
    if p.exists(): raise FileExistsError('Choose a new output path')
    p.parent.mkdir(parents=True,exist_ok=True)
    return p

def finalize(src,dest):
    video_info(src)
    ff(['-i',str(src),'-f','null','-'])
    # Publish only complete decodable media; never replace an existing file.
    with Path(src).open('rb') as a, Path(dest).open('xb') as b: shutil.copyfileobj(a,b)
    return {'output':str(dest),'duration':duration(probe(dest))}

def node_cli(project, package):
    root=Path(project).resolve(strict=True)
    base=root/'node_modules'/package
    if not (base/'package.json').is_file() and package=='hyperframes' and os.name=='nt':
        base=Path(os.environ.get('APPDATA',''))/'npm'/'node_modules'/package
    meta=json.loads((base/'package.json').read_text(encoding='utf-8'))
    bins=meta['bin']; entry=bins if isinstance(bins,str) else bins.get(package.split('/')[-1]) or next(iter(bins.values()))
    entry=(base/entry).resolve(strict=True)
    if not entry.is_relative_to(base.resolve()): raise ValueError('Unexpected CLI location')
    return [tool('node'),str(entry)]

def render_motion_project(kind,project,output,entry='',composition=''):
    """Run an explicitly selected trusted project with its installed Node dependencies."""
    out=new_output(output); root=Path(project).resolve(strict=True)
    with tempfile.TemporaryDirectory(dir=out.parent) as d:
        temp=Path(d)/'render.mp4'
        if kind=='hyperframes':
            args=node_cli(root,'hyperframes')+['render','--output',str(temp)]
        elif kind=='remotion':
            source=(root/entry).resolve(strict=True)
            if not source.is_relative_to(root) or not composition or composition.startswith('-'): raise ValueError('Invalid entry/composition')
            args=node_cli(root,'@remotion/cli')+['render',str(source),composition,str(temp)]
        else: raise ValueError('Unknown motion engine')
        run(args,cwd=root,timeout=3600)
        return finalize(temp,out)

def render_blender(source,output,fps=30):
    p=Path(source).resolve(strict=True); out=new_output(output)
    if p.suffix.lower()!='.blend' or not 1<=fps<=120: raise ValueError('Select blend and valid frame rate')
    with tempfile.TemporaryDirectory(dir=out.parent) as d:
        folder=Path(d)
        run([tool('blender'),'-b',str(p),'-Y','-o',str(folder/'frame_'),'-F','PNG','-x','1','-a'],timeout=7200)
        frames=sorted(folder.glob('frame_*.png'))
        if not frames: raise RuntimeError('Blender produced no PNG frames')
        for i,f in enumerate(frames): f.rename(folder/f'ordered_{i:06}.png')
        tmp=folder/'render.mp4'
        ff(['-framerate',str(fps),'-i',str(folder/'ordered_%06d.png'),'-vf','pad=ceil(iw/2)*2:ceil(ih/2)*2','-c:v','libx264','-pix_fmt','yuv420p','-movflags','+faststart',str(tmp)])
        return finalize(tmp,out)

def local_url(port,path):
    if not isinstance(port,int) or not 1<=port<=65535: raise ValueError('Invalid localhost port')
    return f'http://127.0.0.1:{port}'+path

def request(port,path,data=None,raw=False):
    req=urllib.request.Request(local_url(port,path),data=None if data is None else json.dumps(data).encode(),headers={'Content-Type':'application/json'})
    # No proxy, no redirects to remote hosts.
    class NoRedirect(urllib.request.HTTPRedirectHandler):
        def redirect_request(self,*args,**kwargs): return None
    opener=urllib.request.build_opener(urllib.request.ProxyHandler({}),NoRedirect())
    with opener.open(req,timeout=60) as response:
        if raw: return response.read(300_000_001)
        return json.loads(response.read(16_000_001))

def comfy_generate(workflow,output,port=8188,timeout=1800,progress=lambda x:None):
    """Submit a user-reviewed API-format graph to their running local ComfyUI."""
    out=new_output(output); graph=json.loads(Path(workflow).read_text(encoding='utf-8'))
    if not isinstance(graph,dict) or not graph or not all(isinstance(n,dict) and isinstance(n.get('class_type'),str) for n in graph.values()): raise ValueError('Export API-format workflow from ComfyUI')
    ident=request(port,'/prompt',{'prompt':graph})['prompt_id']
    if not re.fullmatch(r'[A-Za-z0-9_-]+',ident): raise RuntimeError('Invalid prompt ID')
    deadline=time.monotonic()+timeout
    while time.monotonic()<deadline:
        history=request(port,'/history/'+ident).get(ident)
        if history:
            if history.get('status',{}).get('status_str')=='error': raise RuntimeError('ComfyUI execution error')
            for node in history.get('outputs',{}).values():
                for records in node.values():
                    if not isinstance(records,list): continue
                    for a in records:
                        if not isinstance(a,dict) or a.get('type')!='output': continue
                        filename=a.get('filename',''); suffix=Path(filename).suffix.lower()
                        if suffix not in ('.mp4','.webm','.mov','.mkv','.gif'): continue
                        data=request(port,'/view?'+urllib.parse.urlencode({'filename':filename,'subfolder':a.get('subfolder',''),'type':'output'}),raw=True)
                        if not data or len(data)>300_000_000: raise RuntimeError('Output exceeds 300 MB or is empty')
                        with tempfile.TemporaryDirectory(dir=out.parent) as d:
                            src=Path(d)/('generated'+suffix); src.write_bytes(data)
                            tmp=Path(d)/'render.mp4'
                            ff(['-i',str(src),'-map','0:v:0','-map','0:a?','-vf','pad=ceil(iw/2)*2:ceil(ih/2)*2','-c:v','libx264','-pix_fmt','yuv420p','-c:a','aac',str(tmp)])
                            return finalize(tmp,out)
            raise RuntimeError('Workflow finished without a supported video output')
        progress('ComfyUI: waiting for local workflow '+ident); time.sleep(2)
    raise TimeoutError('ComfyUI timed out; the job may still run on its server')

def process_clip(source,output,effect):
    """Local deterministic effects, not neural enhancement."""
    source=Path(source).resolve(strict=True); out=new_output(output)
    filters={'stabilize':'deshake','denoise':'hqdn3d=2:1.5:3:2','sharpen':'unsharp=5:5:0.65:5:5:0','smooth60':'minterpolate=fps=60:mi_mode=mci','proxy':'scale=-2:360','warm':'eq=contrast=1.05:saturation=1.08,colorbalance=rs=.035:bs=-.025'}
    if effect not in filters: raise ValueError('Unknown effect')
    with tempfile.TemporaryDirectory(dir=out.parent) as d:
        tmp=Path(d)/'render.mp4'; ff(['-i',str(source),'-map','0:v:0','-map','0:a?','-vf',filters[effect]+',pad=ceil(iw/2)*2:ceil(ih/2)*2','-c:v','libx264','-preset','veryfast','-crf','20','-pix_fmt','yuv420p','-c:a','aac',str(tmp)])
        return finalize(tmp,out)

def inspect_media(path):
    p=Path(path).resolve(strict=True); info=video_info(p); d=duration(info)
    video=next(x for x in info['streams'] if x['codec_type']=='video')
    _,log=run([tool('ffmpeg'),'-hide_banner','-nostdin','-i',str(p),'-vf','blackdetect=d=0.4:pix_th=0.1,freezedetect=n=0.003:d=2','-af','silencedetect=n=-40dB:d=1,volumedetect','-f','null','-'],timeout=1800)
    warnings=[line.strip() for line in log.splitlines() if any(k in line for k in ('black_start:','freeze_start:','silence_start:','mean_volume:','max_volume:'))]
    ff(['-i',str(p),'-f','null','-'])
    return {'duration':d,'width':video['width'],'height':video['height'],'codec':video['codec_name'],'has_audio':any(x['codec_type']=='audio' for x in info['streams']),'decoded':True,'observations':warnings[:100],'note':'Technical observations only; intentional black, quiet or static scenes may be valid.'}

def launch_openmontage(folder,agent):
    """Open an interactive CLI in the user's trusted installed OpenMontage checkout."""
    root=Path(folder).resolve(strict=True)
    if not (root/'AGENT_GUIDE.md').is_file() or not (root/'pipeline_defs').is_dir(): raise ValueError('Select an installed OpenMontage checkout')
    if agent not in ('codex','claude'): raise ValueError('Unknown agent')
    if os.name!='nt': raise RuntimeError('Interactive launch supported on Windows; open your terminal in this folder on other OS')
    exe=tool(agent)
    # Dedicated interactive terminal; normal provider approval flow remains active.
    return subprocess.Popen([exe],cwd=root,creationflags=subprocess.CREATE_NEW_CONSOLE)

def launch_weftcut(executable):
    p=Path(executable).resolve(strict=True)
    if os.name!='nt' or p.suffix.lower()!='.exe': raise ValueError('Select your installed WeftCut Windows executable')
    return subprocess.Popen([str(p)],cwd=p.parent)

def _safe_tool(name):
    try: return tool(name)
    except Exception: return shutil.which(name)

def inventory():
    return {k:_safe_tool(k) for k in ('ffmpeg','ffprobe','node','blender','codex','claude','gemini','hyperframes','nvidia-smi')}
