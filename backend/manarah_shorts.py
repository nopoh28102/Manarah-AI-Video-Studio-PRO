"""Transcript-aware candidate discovery; deterministic, reviewable, non-destructive."""
import math,re,tempfile
from pathlib import Path
from captions import read_srt,retime,save_srt
from engine import video_info,duration
from intelligence import render_review
from production import new_output

HOOKS=('كيف','لماذا','متى','ماذا','انتبه','أهم','خطأ','نصيحة','مثال','السبب','الفرق','طريقة','how','why','tip','mistake','example','important','because')

def suggest_shorts(cues,media_duration,minimum=15,maximum=45,limit=5):
    if not 3<=minimum<=maximum<=90 or not 1<=limit<=10:raise ValueError('Invalid short duration or count')
    if not math.isfinite(media_duration) or media_duration<minimum:return []
    rows=sorted((c for c in cues if 0<=c['start']<c['end']<=media_duration+.05),key=lambda c:c['start'])
    candidates=[]
    # Score at most one bounded candidate at each cue start.
    for i,c in enumerate(rows[:10000]):
        a=c['start'];best=None
        for j in range(i,min(len(rows),i+120)):
            b=min(media_duration,rows[j]['end']);length=b-a
            if length>maximum:break
            if length<minimum:continue
            if j>i and rows[j]['start']-rows[j-1]['end']>3:break
            texts=[x['text'] for x in rows[i:j+1]]
            words=re.findall(r'\w+', ' '.join(texts),re.UNICODE)
            if len(words)<5:continue
            opening=' '.join(texts[:2]).lower()
            hook=sum(1 for word in HOOKS if re.search(r'(?<!\w)'+re.escape(word)+r'(?!\w)',opening))
            closure=bool(re.search(r'[.!؟?。]\s*$',texts[-1]))
            score=2*min(hook,3)+int(closure)+min(len(words)/max(length,1),3)-abs(length-(minimum+maximum)/2)*.03
            row={'start':round(a,3),'end':round(b,3),'duration':round(length,3),'score':round(score,2),'preview':' '.join(texts)[:400],'basis':'Transcript cue boundaries, hook keywords, punctuation and speech density; not an engagement prediction.'}
            if best is None or row['score']>best['score']:best=row
        if best:candidates.append(best)
    chosen=[]
    for c in sorted(candidates,key=lambda c:(-c['score'],c['start'])):
        if any(max(c['start'],x['start'])<min(c['end'],x['end']) for x in chosen):continue
        chosen.append(c)
        if len(chosen)==limit:break
    return chosen

def candidates(source,captions,minimum=15,maximum=45,limit=5):
    return suggest_shorts(read_srt(captions),duration(video_info(source)),minimum,maximum,limit)

def export_short(source,captions,start,end,output,fit='cover',focus=.5,progress=lambda s:None):
    p=Path(source).resolve(strict=True);out=new_output(output);d=duration(video_info(p))
    a=float(start);b=float(end)
    if not all(map(math.isfinite,(a,b))) or not 0<=a<b<=d+.02 or not 1<=b-a<=90:raise ValueError('Invalid short range')
    if fit not in ('contain','cover') or not 0<=float(focus)<=1:raise ValueError('Invalid framing')
    with tempfile.TemporaryDirectory(dir=out.parent) as tmp:
        sub=Path(tmp)/'short.srt';save_srt(retime(read_srt(captions),[(a,b)]),sub)
        project={'clips':[{'path':str(p),'start':a,'end':b}],'preset':'portrait','fit':fit,'focus':float(focus),'subtitles':str(sub),'grade':False,'clean_audio':True}
        return render_review(project,out,progress)
