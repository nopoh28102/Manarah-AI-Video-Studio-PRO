"""Install faster-whisper into an isolated user-owned virtual environment only on request."""
import os,sys,subprocess,shutil,json
from pathlib import Path
from engine import run

def env_root():
    return Path(os.environ.get('MANARAH_DB',str(Path.home()/'.manarah-projects.sqlite'))).parent/'speech-runtime'

def python_path():
    root=env_root()/'venv'
    return root/('Scripts/python.exe' if os.name=='nt' else 'bin/python')

def status():
    py=python_path()
    if not py.exists():return {'ready':False,'reason':'Isolated speech runtime is not installed'}
    try:
        run([str(py),'-I','-c','import faster_whisper; print(faster_whisper.__version__)'],timeout=30)
        return {'ready':True,'python':str(py),'models':str(env_root()/'models')}
    except Exception as e:return {'ready':False,'reason':str(e)[-500:]}

def install_speech(progress=lambda s:None):
    root=env_root();root.mkdir(parents=True,exist_ok=True);py=python_path()
    if not py.exists():
        launcher=shutil.which('py') if os.name=='nt' else shutil.which('python3')
        py_cmd=None
        if os.name=='nt' and launcher:
            for ver in ('-3.12','-3.13','-3.11','-3.14'):
                try:
                    run([launcher,ver,'-c','import sys; assert sys.version_info>=(3,10)'],timeout=15)
                    py_cmd=[launcher,ver]; break
                except Exception: pass
        if not py_cmd:
            fallback=shutil.which('python') or shutil.which('python3')
            if not fallback:raise RuntimeError('Install Python 3.10+ first using the engine manager and restart Studio')
            py_cmd=[fallback]
        progress('Creating isolated local speech runtime')
        run([*py_cmd,'-m','venv',str(root/'venv')],timeout=300)
    progress('Installing faster-whisper in isolated runtime from PyPI')
    run([str(py),'-m','pip','--disable-pip-version-check','install','--index-url','https://pypi.org/simple','faster-whisper==1.2.1'],timeout=1800)
    result=status()
    if not result['ready']:raise RuntimeError(result.get('reason','Speech runtime failed'))
    return result

def isolated_transcribe(path,output,model='small',language='ar'):
    ready=status()
    if not ready['ready']:raise RuntimeError('Install the isolated speech runtime from Settings first')
    if model not in ('tiny','base','small','medium'):raise ValueError('Unsupported model')
    p=Path(path).resolve(strict=True);out=Path(output).resolve()
    if out.suffix.lower()!='.srt' or out.exists():raise ValueError('Choose new SRT output')
    runner=Path(os.environ.get('MANARAH_STT_RUNNER',str(Path(__file__).with_name('stt_runner.py')))).resolve(strict=True)
    env={**os.environ,'MANARAH_STT_MODELS':str(env_root()/'models'),'PYTHONUTF8':'1'}
    env.pop('ELEVENLABS_API_KEY',None)
    proc=subprocess.run([ready['python'],'-I',str(runner)],input=json.dumps({'path':str(p),'output':str(out),'model':model,'language':language}),encoding='utf-8',errors='replace',capture_output=True,env=env,timeout=7200)
    if proc.returncode:raise RuntimeError(proc.stderr[-2000:] or 'Speech runtime exited')
    result=json.loads(proc.stdout)
    if not result['ok']:raise RuntimeError(result['error'])
    if not out.is_file():raise RuntimeError('No subtitles generated')
    return str(out)
