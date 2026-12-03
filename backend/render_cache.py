"""Opt-in local cache of exact normalized clip renders; bounded, invalidation-safe."""
import hashlib,json,os,re,shutil,time,uuid
from pathlib import Path
from engine import probe,duration,tool

LIMIT=2*1024**3
def root():
    p=Path(os.environ.get('MANARAH_DB',str(Path.home()/'.manarah-projects.sqlite'))).parent/'render-cache-v1'
    p.mkdir(parents=True,exist_ok=True)
    return p

def fingerprint(paths,args):
    rows=[]
    for value in [*paths,tool('ffmpeg')]:
        p=Path(value).resolve(strict=True);s=p.stat()
        rows.append([str(p),s.st_size,s.st_mtime_ns,s.st_ctime_ns])
    return hashlib.sha256(json.dumps([1,rows,args],ensure_ascii=False,separators=(',',':'),allow_nan=False).encode()).hexdigest()

def entries():
    return [p for p in root().iterdir() if re.fullmatch(r'[0-9a-f]{64}\.mp4',p.name) and p.is_file() and not p.is_symlink()]

def status(clear=False):
    for p in entries():
        if clear:
            try:p.unlink()
            except OSError:pass
    rows=entries()
    return {'files':len(rows),'bytes':sum(p.stat().st_size for p in rows),'limit':LIMIT}

def copy_cached(key,dest,expected):
    p=root()/(key+'.mp4')
    try:
        if not p.is_file() or p.is_symlink():return False
        info=probe(p)
        if abs(duration(info)-expected)>.18 or not any(s['codec_type']=='video' for s in info['streams']) or not any(s['codec_type']=='audio' for s in info['streams']):raise ValueError('Invalid cached media')
        shutil.copyfile(p,dest)
        os.utime(p,None)
        return True
    except Exception:
        try:Path(dest).unlink(missing_ok=True);p.unlink(missing_ok=True)
        except OSError:pass
        return False

def store(key,source):
    try:
        source=Path(source);size=source.stat().st_size
        if size<=0 or size>LIMIT//2:return
        p=root();dest=p/(key+'.mp4')
        tmp=p/('.tmp-'+uuid.uuid4().hex)
        try:
            shutil.copyfile(source,tmp);os.replace(tmp,dest)
        finally:tmp.unlink(missing_ok=True)
        rows=sorted(entries(),key=lambda p:p.stat().st_mtime)
        total=sum(p.stat().st_size for p in rows)
        for f in rows:
            if total<=LIMIT:break
            n=f.stat().st_size;f.unlink();total-=n
    except OSError:
        pass
