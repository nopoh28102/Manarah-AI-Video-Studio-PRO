"""Versioned project snapshots, portable JSON manifests; no executable content."""
import json, math, time
from pathlib import Path
from engine import PRESETS,save_project
from timeline_bridge import EXTENDED_PRESETS, LAYER_KINDS

def check_project(data):
    if not isinstance(data,dict) or not isinstance(data.get('clips'),list) or len(data['clips'])>200 or not isinstance(data.get('layers',[]),list) or len(data.get('layers',[]))>64:raise ValueError('Invalid project structure')
    p=dict(data)
    if p.get('preset','landscape') not in EXTENDED_PRESETS:raise ValueError('Unknown project preset')
    def numeric(v):
        return isinstance(v,(int,float)) and not isinstance(v,bool) and math.isfinite(v)
    for c in p['clips']:
        if not isinstance(c,dict) or not isinstance(c.get('path'),str) or not c['path'] or not numeric(c.get('start')) or not numeric(c.get('end')) or not 0<=c['start']<c['end']:raise ValueError('Invalid source clip')
    for l in p.get('layers',[]):
        if not isinstance(l,dict) or l.get('kind') not in LAYER_KINDS or not numeric(l.get('start')) or not numeric(l.get('duration')) or l['start']<0 or l['duration']<=0:raise ValueError('Invalid timed layer')
        if l.get('kind') not in ('text','adjustment','effect') and not isinstance(l.get('path'),str):raise ValueError('Timed media layer requires path')
    if len(json.dumps(p,ensure_ascii=False,allow_nan=False))>4_000_000:raise ValueError('Project too large')
    return p

def detect_missing_media(project):
    missing=[]
    seen=set()
    for c in project.get('clips',[]):
        path=c.get('path')
        if path and path not in seen:
            seen.add(path)
            if not Path(path).is_file(): missing.append({'kind':'clip','path':path,'name':Path(path).name})
    for l in project.get('layers',[]):
        path=l.get('path')
        if path and path not in seen:
            seen.add(path)
            if not Path(path).is_file(): missing.append({'kind':l.get('kind','layer'),'path':path,'name':Path(path).name})
    for k in ('music','subtitles'):
        path=project.get(k)
        if path and path not in seen:
            seen.add(path)
            if not Path(path).is_file(): missing.append({'kind':k,'path':path,'name':Path(path).name})
    return {'missing':missing,'totalChecked':len(seen),'allPresent':len(missing)==0}

def relink_media(project, mapping):
    if not isinstance(mapping,dict): raise ValueError('Invalid relink mapping')
    updated=json.loads(json.dumps(project))
    replaced=0
    for c in updated.get('clips',[]):
        if c.get('path') in mapping:
            c['path']=str(Path(mapping[c['path']]).resolve(strict=True)); replaced+=1
    for l in updated.get('layers',[]):
        if l.get('path') in mapping:
            l['path']=str(Path(mapping[l['path']]).resolve(strict=True)); replaced+=1
    for k in ('music','subtitles'):
        if updated.get(k) in mapping:
            updated[k]=str(Path(mapping[updated[k]]).resolve(strict=True)); replaced+=1
    return {'project':updated,'replaced':replaced}

def setup(conn):
    conn.execute('CREATE TABLE IF NOT EXISTS project_versions (id INTEGER PRIMARY KEY AUTOINCREMENT,name TEXT NOT NULL,data TEXT NOT NULL,created REAL NOT NULL)')
    conn.execute('CREATE INDEX IF NOT EXISTS versions_by_name ON project_versions(name,id)')

def save_version(conn,name,project):
    p=check_project(project);setup(conn);data=json.dumps(p,ensure_ascii=False,allow_nan=False);now=time.time()
    old=conn.execute('SELECT data FROM projects WHERE name=?',(name,)).fetchone()
    if not old or json.loads(old[0])!=p:
        conn.execute('INSERT INTO project_versions(name,data,created) VALUES(?,?,?)',(name,data,now))
        conn.execute('DELETE FROM project_versions WHERE name=? AND id NOT IN (SELECT id FROM project_versions WHERE name=? ORDER BY id DESC LIMIT 30)',(name,name))
    conn.execute('INSERT INTO projects VALUES(?,?,?) ON CONFLICT(name) DO UPDATE SET data=excluded.data,updated=excluded.updated',(name,data,now))
    return {'name':name}

def list_versions(conn,name):
    setup(conn)
    return [{'id':i,'created':t} for i,t in conn.execute('SELECT id,created FROM project_versions WHERE name=? ORDER BY id DESC',(name,))]

def get_version(conn,name,version):
    setup(conn)
    row=conn.execute('SELECT data FROM project_versions WHERE name=? AND id=?',(name,int(version))).fetchone()
    if not row:raise ValueError('Version not found')
    return check_project(json.loads(row[0]))

def write_manifest(project,name,output):
    p=check_project(project);out=Path(output).resolve()
    if out.suffix.lower()!='.json' or out.exists():raise ValueError('Choose a new JSON filename')
    save_project(out,{'format':'manarah-project','version':1,'name':str(name)[:120],'project':p})
    return {'output':str(out)}

def read_manifest(source):
    p=Path(source).resolve(strict=True)
    if p.stat().st_size>4_000_000:raise ValueError('Project manifest too large')
    obj=json.loads(p.read_text(encoding='utf-8-sig'))
    if obj.get('format')!='manarah-project' or obj.get('version')!=1:raise ValueError('Unsupported manifest format')
    return {'name':str(obj.get('name','Imported project'))[:120],'project':check_project(obj['project'])}
