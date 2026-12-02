"""Local, optional face-aware reframe. No identity recognition, no network."""
import json
import math
import os
import subprocess
from pathlib import Path

# Fixed code in a user-selected Python environment with OpenCV installed.
DETECT=r'''
import cv2,json,sys
d=json.load(sys.stdin)
cap=cv2.VideoCapture(d["path"])
detector=cv2.CascadeClassifier(cv2.data.haarcascades+"haarcascade_frontalface_default.xml")
if not cap.isOpened() or detector.empty():raise RuntimeError("Camera analysis unavailable")
rows=[]
for t in d["times"]:
    cap.set(cv2.CAP_PROP_POS_MSEC,t*1000)
    ok,img=cap.read()
    if not ok:continue
    h,w=img.shape[:2]
    if h<=0 or w<=0:continue
    ratio=min(1,640/max(w,h))
    small=cv2.resize(img,(max(1,round(w*ratio)),max(1,round(h*ratio))))
    gray=cv2.equalizeHist(cv2.cvtColor(small,cv2.COLOR_BGR2GRAY))
    faces=detector.detectMultiScale(gray,scaleFactor=1.1,minNeighbors=6,minSize=(32,32))
    sh,sw=gray.shape
    if len(faces)==1:
        x,y,fw,fh=[float(v) for v in faces[0]]
        rows.append({"time":t,"x":(x+fw/2)/sw,"y":(y+fh/2)/sh,"w":fw/sw,"h":fh/sh,"aspect":w/h})
    elif len(faces)>1:
        rows.append({"time":t,"multiple":True})
cap.release()
print(json.dumps(rows))
'''

def finite(x):
    return not isinstance(x,bool) and isinstance(x,(int,float)) and math.isfinite(x)

def build_track(rows,times,start,end,preset,target_aspect):
    if not isinstance(rows,list) or any(not isinstance(r,dict) or r.get('multiple') for r in rows):return None
    good=[r for r in rows if all(finite(r.get(k)) for k in ('time','x','y','w','h','aspect')) and
          start<=r['time']<=end and 0<=r['x']<=1 and 0<=r['y']<=1 and 0<r['w']<=1 and 0<r['h']<=1 and r['aspect']>0]
    if len(good)<max(3,math.ceil(.75*len(times))):return None
    good.sort(key=lambda r:r['time'])
    if any(b['time']<=a['time'] or abs(b['x']-a['x'])>.24 or abs(b['y']-a['y'])>.24 for a,b in zip(good,good[1:])):return None
    # Skip whenever the face occupies too much of the available crop.
    if any(r['w']>.65*min(1,target_aspect/r['aspect']) or r['h']>.65*min(1,r['aspect']/target_aspect) for r in good):return None
    points=[];x=good[0]['x'];y=good[0]['y']
    for r in good:
        x=.55*x+.45*r['x'];y=.55*y+.45*r['y']
        # Headroom: face sits a little above the crop center.
        points.append({'time':round(r['time']-start,4),'x':round(x,5),'y':round(min(.98,y+.06),5)})
    return {'sourceStart':start,'sourceEnd':end,'preset':preset,'points':points}

def detect(path,start,end,preset,target_aspect,python_exe):
    exe=Path(python_exe).resolve(strict=True)
    if not exe.is_file():raise ValueError('Choose Python with OpenCV installed')
    length=end-start
    if length<2:return None
    n=max(4,min(12,math.ceil(length/2)))
    times=[start+length*(i+.5)/n for i in range(n)]
    env={k:v for k,v in os.environ.items() if k.upper() not in ('PIXABAY_API_KEY','PEXELS_API_KEY','ELEVENLABS_API_KEY')}
    p=subprocess.run([str(exe),'-I','-c',DETECT],input=json.dumps({'path':str(Path(path).resolve(strict=True)),'times':times}),
        encoding='utf-8',errors='replace',capture_output=True,timeout=120,env=env)
    if p.returncode or len(p.stdout)>30000:raise RuntimeError('OpenCV analysis failed; install opencv-python-headless in the selected environment')
    return build_track(json.loads(p.stdout),times,start,end,preset,target_aspect)

def crop_filter(clip,preset,w,h):
    track=clip.get('cameraTrack')
    if not isinstance(track,dict) or track.get('preset')!=preset or track.get('sourceStart')!=clip.get('start') or track.get('sourceEnd')!=clip.get('end'):
        return None
    if clip.get('speed',1)!=1 or clip.get('reverse') or clip.get('freezeFrame') or clip.get('crop'):return None
    pts=track.get('points')
    if not isinstance(pts,list) or not 3<=len(pts)<=12:return None
    total=float(clip['end'])-float(clip['start'])
    if any(not isinstance(p,dict) or not all(finite(p.get(k)) for k in ('time','x','y')) or
           not 0<=p['time']<=total or not 0<=p['x']<=1 or not 0<=p['y']<=1 for p in pts):return None
    if any(b['time']<=a['time'] for a,b in zip(pts,pts[1:])):return None
    def curve(k):
        expr=f"{pts[-1][k]:.5f}"
        for a,b in reversed(list(zip(pts,pts[1:]))):
            start=a['time'];stop=b['time'];v=a[k];delta=b[k]-v
            interp=f"({v:.5f}+({delta:.5f})*clip((t-{start:.4f})/{stop-start:.4f},0,1))"
            expr=f"if(lt(t,{stop:.4f}),{interp},{expr})"
        return expr
    # Output crop remains constant-sized; x/y are smooth time-dependent expressions.
    return [f'scale={w}:{h}:force_original_aspect_ratio=increase:force_divisible_by=2',
            f"crop={w}:{h}:x='clip(iw*({curve('x')})-ow/2,0,iw-ow)':y='clip(ih*({curve('y')})-oh/2,0,ih-oh)'",
            'setsar=1']
