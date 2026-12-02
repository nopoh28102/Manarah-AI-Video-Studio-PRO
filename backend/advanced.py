"""Optional native engines. Run only explicit user-selected binaries; preserve originals."""
import json, os, re, shutil, subprocess, tempfile
from pathlib import Path
from engine import tool, run, ff, probe, duration, video_info
from production import new_output,finalize,inventory

def _safe_which(name):
    try: return tool(name)
    except Exception: return shutil.which(name)

def extended_inventory():
    result=inventory()
    result.update({x:_safe_which(x) for x in ('elevenlabs','ollama','git','winget','deep-filter','realesrgan-ncnn-vulkan','rife-ncnn-vulkan')})
    if result.get('nvidia-smi'):
        try: result['gpu']=run([result['nvidia-smi'],'--query-gpu=name,memory.total,driver_version','--format=csv,noheader'],timeout=20)[0].strip()
        except Exception as e: result['gpu']=str(e)
    return result

def setup_engines(core=True,detect=False,progress=lambda s:None,tools=False):
    if os.name!='nt':raise ValueError('Engine setup is Windows-only')
    script=Path(os.environ.get('MANARAH_ENGINE_SETUP','')).resolve(strict=True)
    if not script.is_file() or script.name!='setup-engines.ps1':raise RuntimeError('Setup script unavailable')
    progress('Checking installed prerequisites; existing installations will not be upgraded')
    args=[tool('powershell'),'-NoProfile','-ExecutionPolicy','Bypass','-File',str(script)]
    if core:args+=['-CoreOnly']
    if detect:args+=['-DetectOnly']
    if tools:args+=['-IncludeTools']
    stdout,stderr=run(args,timeout=7200)
    return {'log':(stdout+'\n'+stderr)[-12000:],'restart_required':not detect}

def install(kind):
    ids={'ffmpeg':'Gyan.FFmpeg','node':'OpenJS.NodeJS.LTS','blender':'BlenderFoundation.Blender','ollama':'Ollama.Ollama','git':'Git.Git','python':'Python.Python.3.12'}
    if os.name!='nt' or kind not in ids: raise ValueError('Unsupported package')
    executable={'ffmpeg':'ffmpeg','node':'node','blender':'blender','ollama':'ollama','git':'git'}.get(kind)
    if executable and shutil.which(executable):return {'package':ids[kind],'message':'Already present; skipped'}
    if kind=='python' and shutil.which('py'):
        try:
            run([tool('py'),'-3.12','-c','import sys'],timeout=15)
            return {'package':ids[kind],'message':'Python 3.12 already present; skipped'}
        except RuntimeError:pass
    stdout,_=run([tool('winget'),'install','--id',ids[kind],'-e','--source','winget','--no-upgrade','--accept-package-agreements','--accept-source-agreements'],timeout=1800)
    return {'package':ids[kind],'message':'Restart Studio after installation to refresh PATH.','log':stdout[-3000:]}

def eleven_login():
    run([tool('elevenlabs'),'auth','login'],timeout=300)
    return {'message':'Official CLI login completed. Credentials remain in CLI keyring.'}

def gemini_login():
    exe=tool('gemini')
    if os.name!='nt':
        raise RuntimeError('Run `gemini` in your terminal to complete Google OAuth sign-in.')
    p=subprocess.Popen(['cmd.exe','/k',f'"{exe}"'],creationflags=subprocess.CREATE_NEW_CONSOLE)
    return {'pid':p.pid,'message':'Opened official Gemini CLI terminal. Sign in with your Google account, then click Refresh Inventory.'}

def eleven_cli_voice(text,voice,output):
    if not re.fullmatch(r'[A-Za-z0-9_-]{1,80}',voice) or not 1<=len(text)<=5000: raise ValueError('Invalid text or voice')
    out=Path(output).resolve()
    if out.exists() or out.suffix.lower()!='.mp3':raise ValueError('Choose a new MP3 path')
    with tempfile.TemporaryDirectory(dir=out.parent) as d:
        temp=Path(d)/'voice.mp3'
        run([tool('elevenlabs'),'text-to-speech','convert','--voice-id',voice,'--text',text,'--model-id','eleven_multilingual_v2','--output',str(temp)],timeout=300)
        if not any(s['codec_type']=='audio' for s in probe(temp)['streams']):raise RuntimeError('No generated audio')
        with temp.open('rb') as a,out.open('xb') as b:shutil.copyfileobj(a,b)
    return str(out)

def neural(source,output,executable,kind,progress=lambda x:None):
    p=Path(source).resolve(strict=True); exe=Path(executable).resolve(strict=True); out=new_output(output)
    info=video_info(p); d=duration(info); audio=any(s['codec_type']=='audio' for s in info['streams'])
    if kind not in ('deepfilter','esrgan','rife'):raise ValueError('Unknown neural engine')
    if d>120:raise ValueError('Preview safety limit: select a source shorter than two minutes')
    with tempfile.TemporaryDirectory(dir=out.parent) as folder:
        root=Path(folder); temp=root/'result.mp4'
        if kind=='deepfilter':
            if not audio:raise ValueError('Source contains no audio')
            wav=root/'input.wav'; cleaned=root/'clean'; cleaned.mkdir()
            ff(['-i',str(p),'-vn','-ac','1','-ar','48000',str(wav)])
            progress('DeepFilterNet noise suppression')
            run([str(exe),str(wav),'--output-dir',str(cleaned)],cwd=exe.parent,timeout=1800)
            tracks=list(cleaned.glob('*.wav'))
            if len(tracks)!=1:raise RuntimeError('Expected one enhanced WAV')
            ff(['-i',str(p),'-i',str(tracks[0]),'-map','0:v:0','-map','1:a:0','-c:v','libx264','-c:a','aac','-t',str(d),str(temp)])
        else:
            frames=root/'frames'; result=root/'result';frames.mkdir();result.mkdir()
            progress('Extracting frames at constant 30fps')
            ff(['-i',str(p),'-vf','fps=30','-start_number','0',str(frames/'%08d.png')])
            originals=sorted(frames.glob('*.png'))
            if not originals:raise RuntimeError('No extracted frames')
            if kind=='esrgan':
                progress('Real-ESRGAN 2x')
                run([str(exe),'-i',str(frames),'-o',str(result),'-n','realesr-animevideov3','-s','2','-f','png'],cwd=exe.parent,timeout=7200)
                rate=30
                if len(list(result.glob('*.png')))!=len(originals):raise RuntimeError('Unexpected upscale frame count')
            else:
                progress('RIFE 2x frame interpolation')
                run([str(exe),'-i',str(frames),'-o',str(result),'-n',str(len(originals)*2),'-f','%08d.png'],cwd=exe.parent,timeout=7200)
                rate=60
                if abs(len(list(result.glob('*.png')))-len(originals)*2)>2:raise RuntimeError('Unexpected interpolation frame count')
            ordered=root/'ordered';ordered.mkdir()
            for i,f in enumerate(sorted(result.glob('*.png'))):f.rename(ordered/f'{i:08}.png')
            args=['-framerate',str(rate),'-start_number','0','-i',str(ordered/'%08d.png'),'-i',str(p),'-map','0:v:0']
            if audio:args+=['-map','1:a:0','-c:a','aac']
            ff(args+['-t',str(d),'-c:v','libx264','-pix_fmt','yuv420p','-movflags','+faststart',str(temp)])
        return finalize(temp,out)
