"""CPU-only ROI template tracking on reduced-resolution frames.
Explicit user rectangle, no identification, no neural inference, no model download."""
import math,tempfile
from pathlib import Path
from engine import ff,probe,duration

def bounded(v,lo,hi):
    if isinstance(v,bool) or not isinstance(v,(int,float)) or not math.isfinite(v) or not lo<=v<=hi:raise ValueError('Invalid tracking parameter')
    return float(v)

def track_frames(frames,w,h,roi):
    x,y,rw,rh=roi
    if not frames or any(len(f)!=w*h for f in frames):raise ValueError('Invalid frames')
    # Sample the fixed template on a small regular grid; normalize illumination by its mean.
    coords=[(a,b) for b in range(1,rh-1,max(1,rh//8)) for a in range(1,rw-1,max(1,rw//8))]
    ref=[frames[0][(y+b)*w+x+a] for a,b in coords]
    avg=sum(ref)/len(ref);ref=[v-avg for v in ref]
    if sum(v*v for v in ref)/len(ref)<90:raise ValueError('Select a textured object, not a flat region')
    norm=math.sqrt(sum(v*v for v in ref))
    rows=[{'x':x/w,'y':y/h,'confidence':1.0}]
    for frame in frames[1:]:
        candidates=[]
        # Search around previous location; no global re-identification after occlusion.
        for yy in range(max(0,y-12),min(h-rh,y+12)+1,2):
            for xx in range(max(0,x-12),min(w-rw,x+12)+1,2):
                vals=[frame[(yy+b)*w+xx+a] for a,b in coords]
                mean=sum(vals)/len(vals);var=sum((v-mean)**2 for v in vals)
                score=sum(a*(b-mean) for a,b in zip(ref,vals))/(norm*math.sqrt(var)) if var>1 else -1
                candidates.append((score,xx,yy))
        if not candidates:raise RuntimeError('Tracking window lost')
        best=max(candidates)
        distinct=max((c[0] for c in candidates if abs(c[1]-best[1])+abs(c[2]-best[2])>8),default=-1)
        if best[0]<.65 or best[0]-distinct<.025:raise RuntimeError('Tracking ambiguous or occluded; choose a shorter range or clearer object')
        _,x,y=best;rows.append({'x':x/w,'y':y/h,'confidence':round(best[0],3)})
    return rows

def track(source,start,end,roi,progress=lambda s:None):
    src=Path(source).resolve(strict=True);info=probe(src);length=duration(info)
    start=bounded(start,0,length);end=bounded(end,start,length)
    if not 1<=end-start<=20:raise ValueError('Track a 1–20 second simple clip')
    if not isinstance(roi,dict):raise ValueError('Select source rectangle')
    x=bounded(roi.get('x'),0,.95);y=bounded(roi.get('y'),0,.95)
    rw=bounded(roi.get('width'),.08,.65);rh=bounded(roi.get('height'),.08,.65)
    if x+rw>1 or y+rh>1:raise ValueError('Rectangle outside source')
    # Fixed tiny raster: coordinates remain normalized, source is never rewritten.
    w,h=160,90;px,py=round(x*w),round(y*h);pw,ph=round(rw*w),round(rh*h)
    if px+pw>w or py+ph>h or min(pw,ph)<6:raise ValueError('Rectangle too small')
    with tempfile.TemporaryDirectory(prefix='tracking-') as tmp:
        out=Path(tmp)/'frames.raw'
        progress('Decode low-resolution tracking samples')
        ff(['-ss',str(start),'-i',str(src),'-t',str(end-start),'-an','-vf','fps=4,scale=160:90,format=gray','-f','rawvideo',str(out)])
        raw=out.read_bytes()
    if len(raw)>w*h*81 or len(raw)%(w*h):raise RuntimeError('Unexpected sample count')
    frames=[raw[i:i+w*h] for i in range(0,len(raw),w*h)]
    if len(frames)<4:raise RuntimeError('Insufficient tracking frames')
    rows=track_frames(frames,w,h,(px,py,pw,ph))
    return {'points':[{'time':i/4,**r} for i,r in enumerate(rows)],'sourceStart':start,'duration':end-start,'method':'cpu-template-tracking','reviewRequired':True}

def layer_keys(points,duration,offset_x=0,offset_y=0):
    if not isinstance(points,list) or not 2<=len(points)<=81:raise ValueError('Invalid track')
    duration=bounded(duration,.1,20);offset_x=bounded(offset_x,-.5,.5);offset_y=bounded(offset_y,-.5,.5)
    keys=[]
    last=-1
    for p in points:
        t=bounded(p['time'],0,duration)
        if t<=last:raise ValueError('Unordered tracking points')
        last=t
        for axis,offset in [('x',offset_x),('y',offset_y)]:
            keys.append({'property':axis,'time':t,'value':max(0,min(.95,bounded(p[axis],0,1)+offset)),'easing':'linear'})
    return keys
