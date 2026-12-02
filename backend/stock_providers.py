"""Explicit-search stock adapters; credentials never returned or persisted."""
import hashlib
import json
import math
import os
import sqlite3
import time
import urllib.error
import urllib.parse
import urllib.request
import uuid
from pathlib import Path
from engine import probe, duration
from motion_studio import motion_workspace_root
from visual_stock import trusted, NoRedirect, LIMIT

SOURCES = {
    'pexels': ('PEXELS_API_KEY','api.pexels.com','https://www.pexels.com/license/'),
    'pixabay': ('PIXABAY_API_KEY','pixabay.com','https://pixabay.com/service/license-summary/'),
}
def status():
    return {p:bool(os.environ.get(v[0])) for p,v in SOURCES.items()}

def request(provider, kind, params, fetch=None):
    if provider not in SOURCES or kind not in ('image','video'): raise ValueError('Invalid provider or media kind')
    key_name,host,_=SOURCES[provider]
    key=os.environ.get(key_name,'').strip()
    if not key: raise ValueError('Configure '+key_name+' in your local environment')
    if provider=='pixabay':
        url='https://pixabay.com/api/'+('videos/' if kind=='video' else '')
        query={**params,'key':key,'safesearch':'true'}
        headers={}
    else:
        url='https://api.pexels.com/v1/'+('videos/search' if kind=='video' else 'search')
        query={**params}
        headers={'Authorization':key}
    # Only hash identifiers; never store credential or URL containing credential.
    fingerprint=hashlib.sha256(json.dumps([provider,kind,params,hashlib.sha256(key.encode()).hexdigest()],sort_keys=True).encode()).hexdigest()
    root=motion_workspace_root()
    with sqlite3.connect(root/'stock-cache.sqlite') as db:
        db.execute('CREATE TABLE IF NOT EXISTS responses (id TEXT PRIMARY KEY, created REAL, data TEXT)')
        row=db.execute('SELECT data FROM responses WHERE id=? AND created>?',(fingerprint,time.time()-86400)).fetchone()
        if row: return json.loads(row[0])
        try:
            req=urllib.request.Request(url+'?'+urllib.parse.urlencode(query),headers={**headers,'User-Agent':'ManarahVideoStudio/2.2'})
            opener=fetch or urllib.request.build_opener(NoRedirect()).open
            with opener(req,timeout=25) as res: raw=res.read(4_000_001)
            if len(raw)>4_000_000: raise ValueError('Stock response too large')
            data=json.loads(raw)
        except urllib.error.HTTPError as e:
            raise RuntimeError(provider+' HTTP '+str(e.code)+'; check credentials or quota') from None
        except (urllib.error.URLError,TimeoutError,OSError,ValueError):
            raise RuntimeError(provider+' request failed; check connectivity') from None
        # Store normalized rows only (no raw provider error or credentials).
        rows=normalize(provider,kind,data)
        db.execute('DELETE FROM responses WHERE created<=?',(time.time()-86400,))
        db.execute('INSERT OR REPLACE INTO responses VALUES (?,?,?)',(fingerprint,time.time(),json.dumps(rows,ensure_ascii=False)))
        return rows

def media_host(provider,url):
    if not isinstance(url,str): return False
    hosts=('images.pexels.com','videos.pexels.com','player.vimeo.com') if provider=='pexels' else ('cdn.pixabay.com','pixabay.com')
    # Direct media only, no video player URLs.
    return any(trusted(url,h) for h in hosts if h!='player.vimeo.com')

def normalize(provider,kind,data):
    rows=[]
    hits=data.get('hits',[]) if provider=='pixabay' else data.get('videos' if kind=='video' else 'photos',[])
    for h in hits[:30]:
        try:
            if provider=='pixabay':
                source=h['pageURL']; artist=h['user']; title=h.get('tags','Pixabay asset')
                if kind=='video':
                    variants=[h.get('videos',{}).get(k,{}) for k in ('large','medium','small','tiny')]
                    v=next(v for v in variants if v.get('url') and 0<v.get('size',0)<=LIMIT and v.get('width',0)<=1920)
                    url=v['url']; width=v['width']; height=v['height']; size=v['size']
                else:
                    url=h.get('largeImageURL') or h['webformatURL'];width=h.get('imageWidth',0);height=h.get('imageHeight',0);size=0
            else:
                source=h['url']; title=h.get('alt') or 'Pexels '+kind
                if kind=='video':
                    artist=h.get('user',{}).get('name','')
                    choices=[v for v in h.get('video_files',[]) if v.get('file_type')=='video/mp4' and v.get('link') and 0<(v.get('width') or 0)<=1920]
                    v=max(choices,key=lambda v:v['width'])
                    url=v['link'];width=v['width'];height=v.get('height') or 0;size=v.get('size') or 0
                else:
                    artist=h['photographer'];url=h['src']['large'];width=h['width'];height=h['height'];size=0
            if not media_host(provider,url) or not any(trusted(source,h) for h in (('pexels.com','www.pexels.com') if provider=='pexels' else ('pixabay.com','www.pixabay.com'))): continue
            if not artist or not 0<=size<=LIMIT: continue
            rows.append({'id':int(h['id']),'provider':provider,'kind':kind,'title':str(title)[:200],
                'artist':str(artist)[:200],'license':provider.title()+' License','licenseUrl':SOURCES[provider][2],
                'sourceUrl':source,'downloadUrl':url,'mime':'video/mp4' if kind=='video' else 'image/jpeg',
                'size':size,'width':width,'height':height})
        except (KeyError,TypeError,ValueError,StopIteration): continue
    return rows

def search(provider,kind,query):
    query=' '.join(str(query or '').split())
    if not 2<=len(query)<=100: raise ValueError('Search query must contain 2–100 characters')
    rows=request(provider,kind,{('q' if provider=='pixabay' else 'query'):query,'per_page':20})
    return {'items':[{k:v for k,v in r.items() if k!='downloadUrl'} for r in rows]}

def import_asset(provider,kind,query,asset_id,start,total,progress=lambda s:None):
    if type(asset_id) is not int or asset_id<=0: raise ValueError('Invalid asset ID')
    if any(isinstance(x,bool) or not isinstance(x,(int,float)) or not math.isfinite(x) for x in (start,total)) or not 0<=start<total-.2: raise ValueError('Invalid insertion time')
    query=' '.join(str(query or '').split())
    if not 2<=len(query)<=100: raise ValueError('Invalid search query')
    rows=request(provider,kind,{('q' if provider=='pixabay' else 'query'):query,'per_page':20})
    asset=next((r for r in rows if r['id']==asset_id),None)
    if not asset: raise ValueError('Asset no longer in search results; search again')
    url=asset['downloadUrl']
    if not media_host(provider,url): raise ValueError('Untrusted media host')
    folder=motion_workspace_root()/'stock'/uuid.uuid4().hex
    folder.mkdir(parents=True)
    out=folder/('asset.mp4' if kind=='video' else 'asset.jpg')
    try:
        progress('Downloading one explicitly selected '+provider+' asset')
        req=urllib.request.Request(url,headers={'User-Agent':'ManarahVideoStudio/2.2'})
        with urllib.request.build_opener(NoRedirect()).open(req,timeout=30) as res,out.open('xb') as f:
            mime=res.headers.get_content_type()
            if mime!=asset['mime']: raise ValueError('Unexpected media type')
            length=res.headers.get('Content-Length')
            if length and int(length)>LIMIT: raise ValueError('Media too large')
            count=0
            while True:
                chunk=res.read(65536)
                if not chunk: break
                count+=len(chunk)
                if count>LIMIT: raise ValueError('Media too large')
                f.write(chunk)
        data=probe(out)
        if not any(s.get('codec_type')=='video' for s in data.get('streams',[])): raise ValueError('Invalid visual stream')
        seconds=min(total-start,4 if kind=='image' else min(6,duration(data)))
        if seconds<.2: raise ValueError('Asset too short')
        provenance={k:v for k,v in asset.items() if k!='downloadUrl'}
        (folder/'attribution.json').write_text(json.dumps(provenance,ensure_ascii=False,indent=2),encoding='utf-8')
        return {'scenes':[{'output':str(out),'title':asset['title'],'start':start,'duration':seconds,'kind':'image' if kind=='image' else 'overlay','provenance':provenance}]}
    except Exception:
        out.unlink(missing_ok=True)
        raise
