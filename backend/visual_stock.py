"""On-demand Wikimedia Commons assets, with conservative license and host validation."""
import html
import json
import math
import re
import tempfile
import urllib.request
import urllib.parse
import uuid
from pathlib import Path
from engine import probe, duration
from motion_studio import motion_workspace_root

API = 'https://commons.wikimedia.org/w/api.php'
LIMIT = 100 * 1024 * 1024
MIMES = {'video/webm':'.webm','video/ogg':'.ogv','video/mp4':'.mp4','image/jpeg':'.jpg','image/png':'.png'}
HEADERS = {'User-Agent':'ManarahVideoStudio/2.2 (https://mnaraty.com; visual asset search)'}

def trusted(url, host):
    u=urllib.parse.urlsplit(url)
    return u.scheme=='https' and u.hostname==host and not u.username and not u.password and u.port in (None,443)

class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self,*args,**kwargs):
        raise ValueError('Unexpected redirect from media provider')

def open_url(url,host):
    if not trusted(url,host): raise ValueError('Unexpected media host')
    return urllib.request.build_opener(NoRedirect()).open(urllib.request.Request(url,headers=HEADERS),timeout=25)

def api(params):
    query={'action':'query','format':'json','prop':'imageinfo','iiprop':'url|mime|size|extmetadata',
           'iiextmetadatafilter':'LicenseShortName|LicenseUrl|Artist|Credit','iilimit':1,**params}
    with open_url(API+'?'+urllib.parse.urlencode(query),'commons.wikimedia.org') as res:
        raw=res.read(4_000_001)
    if len(raw)>4_000_000: raise ValueError('Provider response too large')
    data=json.loads(raw)
    if 'error' in data: raise RuntimeError('Wikimedia query failed')
    return list(data.get('query',{}).get('pages',{}).values())

def plain(value):
    return html.unescape(re.sub(r'<[^>]*>',' ',str(value or ''))).strip()[:500]

def parse(page):
    try:
        info=page['imageinfo'][0]; meta=info.get('extmetadata',{})
        def field(k): return plain(meta.get(k,{}).get('value',''))
        lic=field('LicenseShortName'); artist=field('Artist')
        # Exclude ambiguous, noncommercial and share-alike licenses in this first version.
        if lic not in ('Public domain','CC0','CC0 1.0','CC BY 2.0','CC BY 2.5','CC BY 3.0','CC BY 4.0'): return None
        if lic.startswith('CC BY') and (not artist or not field('LicenseUrl')): return None
        if info['mime'] not in MIMES or not 0<info['size']<=LIMIT or not trusted(info['url'],'upload.wikimedia.org'): return None
        if not trusted(info['descriptionurl'],'commons.wikimedia.org'): return None
        return {'id':int(page['pageid']),'title':plain(page['title']),'mime':info['mime'],'size':info['size'],
                'license':lic,'licenseUrl':field('LicenseUrl'),'artist':artist,'credit':field('Credit'),
                'sourceUrl':info['descriptionurl'],'downloadUrl':info['url']}
    except (KeyError,IndexError,ValueError,TypeError): return None

def search(query):
    query=' '.join(str(query or '').split())
    if not 2<=len(query)<=160: raise ValueError('Enter a search of 2–160 characters')
    results=[parse(p) for p in api({'generator':'search','gsrnamespace':6,'gsrsearch':query,'gsrlimit':35})]
    return {'items':[{k:v for k,v in r.items() if k!='downloadUrl'} for r in results if r][:20]}

def download(page_id,start,total,preset='landscape',progress=lambda s:None):
    if type(page_id) is not int or page_id<=0: raise ValueError('Invalid Commons ID')
    if any(isinstance(x,bool) or not isinstance(x,(int,float)) or not math.isfinite(x) for x in (start,total)) or not 0<=start<total-.2:
        raise ValueError('Invalid insert timing')
    rows=api({'pageids':page_id})
    asset=parse(rows[0]) if rows else None
    if not asset or asset['id']!=page_id: raise ValueError('Asset unavailable or license not supported')
    folder=motion_workspace_root()/'stock'/uuid.uuid4().hex
    folder.mkdir(parents=True)
    out=folder/('asset'+MIMES[asset['mime']])
    try:
        progress('Downloading selected licensed Commons asset')
        size=0
        with open_url(asset['downloadUrl'],'upload.wikimedia.org') as res, out.open('xb') as f:
            if res.headers.get_content_type()!=asset['mime']: raise ValueError('Media MIME changed')
            while True:
                chunk=res.read(65536)
                if not chunk: break
                size+=len(chunk)
                if size>LIMIT: raise ValueError('Asset exceeded download limit')
                f.write(chunk)
        if size!=asset['size']: raise ValueError('Media size changed; retry search')
        data=probe(out)
        if not any(s.get('codec_type')=='video' for s in data.get('streams',[])): raise ValueError('No visual stream')
        length=min(4,total-start) if asset['mime'].startswith('image/') else min(6,total-start,duration(data))
        if length<.2: raise ValueError('Media too short')
        provenance={k:v for k,v in asset.items() if k!='downloadUrl'}
        (folder/'attribution.json').write_text(json.dumps(provenance,ensure_ascii=False,indent=2),encoding='utf-8')
        return {'scenes':[{'output':str(out),'title':asset['title'],'start':start,'duration':length,'kind':'image' if asset['mime'].startswith('image/') else 'overlay','provenance':provenance}]}
    except Exception:
        out.unlink(missing_ok=True)
        raise
