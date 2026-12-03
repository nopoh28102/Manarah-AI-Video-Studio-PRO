"""Map actual source evidence to edited timeline; no identity inference or invented timings."""
import math
from timeline_bridge import effective_clip_duration,TRANSITION_TYPES,_finite

def build_evidence(project,report):
    sources={}
    for r in report.get('clips',[]):
        sources.setdefault(r['path'],[]).append(r)
    result=[];offset=0.
    for clip in project['clips']:
        dur=effective_clip_duration(clip)
        tr=clip.get('transitionIn') or {}
        overlap=min(_finite(tr.get('duration',.5),.5,.05,3),dur*.45,offset*.45) if tr.get('type') in TRANSITION_TYPES and tr.get('type')!='none' else 0
        base=offset-overlap;a,b=clip['start'],clip['end'];speed=clip.get('speed',1)
        def mapped(t):return round(base+((b-t) if clip.get('reverse') else (t-a))/speed,3)
        r=next((r for r in sources.get(clip['path'],[]) if r['start']<=a+.001 and r['end']>=b-.001),None)
        if r:
            rows={'start':round(base,3),'end':round(base+dur,3),'shotChanges':sorted(mapped(t) for t in r.get('shotChanges',[]) if a<t<b),
                  'silences':[],'protected':[],'observations':[]}
            for lo,hi in r.get('silences',[]):
                if hi<=a or lo>=b:continue
                pair=sorted([mapped(max(a,lo)),mapped(min(b,hi))]);rows['silences'].append(pair)
                if report.get('therapySafeGuard') and .9<=hi-lo<=4.5:rows['protected'].append(pair)
            for obs in r.get('visualObservations',[]):
                if a<=obs['time']<=b:rows['observations'].append({'time':mapped(obs['time']),'description':str(obs['description'])[:400]})
            result.append(rows)
        offset=base+dur
    return result

def context_at(start,end,evidence):
    relevant=[r for r in evidence if r['start']<end and start<r['end']]
    cuts=sorted({t for r in relevant for t in r['shotChanges'] if start<t<end})
    protected=any(lo<end and start<hi for r in relevant for lo,hi in r['protected'])
    nearby=[x for r in relevant for x in r['observations'] if start-2<=x['time']<=end+2][:2]
    return {'shotChanges':cuts[:12],'protectedPause':protected,'sampledVisualObservations':nearby,
            'coverage':'source evidence mapped to edit' if relevant else 'caption timing only'}

def stratified(rows,limit):
    if len(rows)<=limit:return list(rows)
    return [rows[round(i*(len(rows)-1)/(limit-1))] for i in range(limit)]
