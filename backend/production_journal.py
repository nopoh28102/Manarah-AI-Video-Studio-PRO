"""Persistent task dependencies and recovery of completed editable work.
No automatic retry, especially for tasks that may consume external credits."""
import json
import os
import re
import time
import uuid
from pathlib import Path
from motion_studio import motion_workspace_root
from timeline_bridge import migrate_to_v2
from captions import save_srt

def atomic(path,data):
    path=Path(path);tmp=path.with_name('.tmp-'+uuid.uuid4().hex)
    try:
        tmp.write_text(json.dumps(data,ensure_ascii=False,allow_nan=False,indent=2),encoding='utf-8')
        os.replace(tmp,path)
    finally:tmp.unlink(missing_ok=True)

class Journal:
    def __init__(self,stage,mode,count,science,sound):
        self.stage=Path(stage)
        tasks=[{'id':'evidence','dependsOn':[],'status':'pending' if science and count else 'skipped'}]
        previous='evidence'
        for i in range(count):
            ident=f'scene:{i+1}'
            tasks.append({'id':ident,'dependsOn':[previous],'status':'pending'})
            previous=ident
        tasks.extend([{'id':'captions','dependsOn':[previous],'status':'pending'},
            {'id':'sound','dependsOn':['captions'],'status':'pending' if sound else 'skipped'},
            {'id':'render','dependsOn':['sound'],'status':'pending'}])
        self.data={'runId':self.stage.name,'mode':mode,'status':'running','tasks':tasks,'checkpoint':None,'updated':time.time()}
        self.flush()
    def flush(self):
        self.data['updated']=time.time();atomic(self.stage/'tasks.json',self.data)
    def task(self,ident):
        return next(t for t in self.data['tasks'] if t['id']==ident)
    def begin(self,ident):
        task=self.task(ident)
        if task['status']!='pending' or any(self.task(x)['status'] not in ('completed','skipped','review_required') for x in task['dependsOn']):raise RuntimeError('Production dependency not ready')
        task['status']='running';self.flush()
    def finish(self,ident,review=False):
        task=self.task(ident)
        if task['status']!='running':raise RuntimeError('Task not running')
        task['status']='review_required' if review else 'completed';self.flush()
    def checkpoint(self,project,cues=None):
        p=migrate_to_v2(project)
        if not p['clips']:return
        # Unique files retain previous recovery snapshots if the worker dies mid-write.
        if cues:
            caption=self.stage/('checkpoint-'+uuid.uuid4().hex+'.srt')
            save_srt(cues,caption);p['subtitles']=str(caption)
        dest=self.stage/('checkpoint-'+uuid.uuid4().hex+'.json')
        atomic(dest,p)
        previous=self.data.get('checkpoint')
        self.data['checkpoint']=dest.name;self.flush()
        if previous and previous!=dest.name:
            # Previous source media is never deleted. Only obsolete JSON checkpoint metadata.
            try:(self.stage/previous).unlink(missing_ok=True)
            except OSError:pass
    def fail(self,error):
        for t in self.data['tasks']:
            if t['status']=='running':t['status']='failed';t['errorType']=type(error).__name__
        self.data['status']='failed';self.flush()
    def complete(self):
        self.data['status']='completed';self.flush()

def _load(folder):
    f=folder/'tasks.json'
    if f.stat().st_size>256000:raise ValueError('Journal too large')
    data=json.loads(f.read_text(encoding='utf-8'))
    if data.get('runId')!=folder.name:raise ValueError('Invalid journal')
    return data

def list_runs():
    rows=[]
    for folder in motion_workspace_root().glob('director-*'):
        if not re.fullmatch(r'director-[0-9a-f]{32}',folder.name) or folder.is_symlink():continue
        try:
            data=_load(folder)
            # No live worker is executing when this serialized worker operation runs.
            if data['status']=='running':data={**data,'status':'interrupted'}
            rows.append(data)
        except (OSError,ValueError,KeyError):continue
    return sorted(rows,key=lambda r:r['updated'],reverse=True)[:30]

def recover(run_id):
    if not isinstance(run_id,str) or not re.fullmatch(r'director-[0-9a-f]{32}',run_id):raise ValueError('Invalid run identifier')
    root=motion_workspace_root().resolve();folder=(root/run_id).resolve(strict=True)
    if folder.parent!=root or folder.name!=run_id:raise ValueError('Invalid run folder')
    data=_load(folder)
    checkpoint=data.get('checkpoint')
    if not isinstance(checkpoint,str) or not re.fullmatch(r'checkpoint-[0-9a-f]{32}\.json',checkpoint):raise ValueError('No completed work available')
    path=(folder/checkpoint).resolve(strict=True)
    if path.parent!=folder or path.stat().st_size>8_000_000:raise ValueError('Invalid checkpoint')
    project=migrate_to_v2(json.loads(path.read_text(encoding='utf-8')))
    if not project['clips']:raise ValueError('No recoverable video')
    return {'project':project,'runId':run_id,'status':data['status'],'note':'Partial timeline may need additional scenes, sound or render. No paid tasks were repeated.'}
