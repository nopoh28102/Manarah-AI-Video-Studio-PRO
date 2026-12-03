"""Bounded FFmpeg thread policy and disk preflight; no OS-wide changes."""
import os,shutil,ctypes,math
from pathlib import Path
from contextvars import ContextVar
from contextlib import contextmanager
ACTIVE=ContextVar('performance_policy',default=None)

def memory():
    try:
        if os.name=='nt':
            class Status(ctypes.Structure):
                _fields_=[('length',ctypes.c_ulong),('load',ctypes.c_ulong)]+[(k,ctypes.c_ulonglong) for k in ('total','available','pageTotal','pageAvailable','virtualTotal','virtualAvailable','extended')]
            s=Status();s.length=ctypes.sizeof(s)
            if not ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(s)):return None,None
            return s.total,s.available
        rows={}
        with open('/proc/meminfo',encoding='ascii') as f:
            for line in f:
                k,v=line.split(':',1)
                if k in ('MemTotal','MemAvailable'):rows[k]=int(v.split()[0])*1024
        return rows.get('MemTotal'),rows.get('MemAvailable')
    except (OSError,ValueError,AttributeError):return None,None

def policy(mode='auto'):
    if mode not in ('auto','light','balanced'):raise ValueError('Unknown performance mode')
    total,available=memory();cpus=max(1,os.cpu_count() or 1)
    gib=1024**3
    low=mode=='light' or (mode=='auto' and (total is None or available is None or total<10*gib or available<4*gib))
    n=min(cpus,1 if low and (available is None or available<2*gib) else 2 if low else 4)
    return {'mode':mode,'effective':'light' if low else 'balanced','cpuThreads':n,'filterThreads':min(2,n),
            'physicalMemoryBytes':total,'availableMemoryBytes':available,'logicalCpuCount':cpus,
            'note':'Thread budgets are advisory per FFmpeg process, not a hard RAM limit. Other engines retain their own controls.'}

@contextmanager
def scope(mode='auto'):
    p=policy(mode);token=ACTIVE.set(p)
    try:yield p
    finally:ACTIVE.reset(token)

def current():
    return ACTIVE.get() or policy()

def ffmpeg_args(args):
    p=current();n=str(p['cpuThreads']);f=str(p['filterThreads'])
    # Preserve explicit per-command thread choices (e.g. PNG encoding).
    result=list(args)
    if '-threads' not in result:
        out=[]
        for arg in result:
            if arg=='-i':out+=['-threads',n]
            out.append(arg)
        result=out[:-1]+['-threads',n]+out[-1:] if out else out
    return ['-filter_threads',f,'-filter_complex_threads',f,*result]

def preflight(plan,output,work):
    from timeline_bridge import EXTENDED_PRESETS,timeline_total_duration
    p=current()
    project=plan['project'];w,h=EXTENDED_PRESETS[project['preset']]
    seconds=sum(float(s['duration']) for s in plan.get('scenes',[]) if s.get('selected',True)) if plan['mode']=='idea' else timeline_total_duration(project)
    if not math.isfinite(seconds) or seconds<=0:raise ValueError('Invalid production length')
    # Conservative planning estimate, not a promise of actual file sizes.
    estimate=int(max(256*1024**2,seconds*max(2_000_000,w*h*2)*4))
    free=shutil.disk_usage(Path(work)).free;dest=shutil.disk_usage(Path(output).parent).free
    if free<estimate or dest<max(128*1024**2,estimate//4):
        raise RuntimeError('Insufficient estimated scratch/output disk space; free space or use shorter sections')
    return {**p,'estimatedScratchBytes':estimate,'scratchFreeBytes':free,'outputFreeBytes':dest,
            'resolution':[w,h],'estimatedSeconds':seconds}
