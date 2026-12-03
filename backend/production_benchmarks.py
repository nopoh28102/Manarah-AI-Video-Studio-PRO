"""Repeatable, offline production fixtures, not a subjective quality benchmark.
Outputs three real video samples and a concise measurement report."""
import argparse,os,json,time,hashlib,tempfile
from pathlib import Path
from engine import ff,probe,duration
from executive_director import plan_idea,plan_raw,execute
from timeline_bridge import timeline_total_duration

def run_benchmarks(output):
    out=Path(output).resolve();out.mkdir(parents=True,exist_ok=True)
    records=[]
    def render(name,plan,**opts):
        start=time.monotonic()
        result=execute(plan,out/(name+'.mp4'),**opts)
        project=result['project'];expected=timeline_total_duration(project)
        if not result['review']['decoded'] or abs(result['duration']-expected)>.3:
            raise RuntimeError('Benchmark export validation failed: '+name)
        records.append({'sample':name+'.mp4','duration':result['duration'],'expectedDuration':expected,'renderSeconds':round(time.monotonic()-start,2),
          'clipCount':len(project['clips']),'layerCount':len(project['layers']),
          'renderers':[x.get('renderer') for x in result['directorLog'] if x.get('stage')=='scene'],
          'audio':result['audioFinal'],'issuesDetected':result['issuesDetected'],'decoded':True})
        return result
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as d:
        root=Path(d);old=os.environ.get('MANARAH_DB');old_renderer=os.environ.get('MANARAH_MOTION_RENDERER')
        os.environ['MANARAH_DB']=str(root/'benchmark.sqlite');os.environ['MANARAH_MOTION_RENDERER']='ffmpeg'
        try:
            p=plan_idea('الذاكرة العاملة\nنحتفظ بالمعلومة ونستخدمها أثناء المهمة','draft')
            for s in p['scenes']:s.update(route='original-motion',duration=4)
            p['scenes'][0]['items']=['استقبال المعلومة','الاحتفاظ بها']
            p['scenes'][1]['items']=['تطبيق','مراجعة']
            render('01-educational-original',p,music=True,sfx=True)
            src=root/'source.mp4';srt=root/'source.srt'
            ff(['-f','lavfi','-i','testsrc2=s=320x180:r=30:d=6','-f','lavfi','-i','sine=frequency=250:duration=6','-c:v','libx264','-c:a','aac',str(src)])
            srt.write_text('1\n00:00:01,000 --> 00:00:04,000\nخطوات توضيحية\n',encoding='utf-8')
            fingerprint=hashlib.sha256(src.read_bytes()).hexdigest()
            p=plan_raw({'preset':'draft','clips':[{'path':str(src),'start':0,'end':6}],'subtitles':str(srt)},'شرح عملي')
            if not p['scenes']:raise RuntimeError('Expected timed explainer')
            for s in p['scenes']:s['route']='original-motion'
            r=render('02-raw-with-explainer',p)
            if hashlib.sha256(src.read_bytes()).hexdigest()!=fingerprint or not r['project']['layers']:raise RuntimeError('Raw source changed or overlay missing')
            # Two original abstract avatar fixtures; no real person or external asset.
            closed=root/'closed.png';opened=root/'open.png';audio=root/'dialogue.wav'
            for path,mouth in [(closed,'drawbox=x=62:y=92:w=36:h=4:color=black:t=fill'),(opened,'drawbox=x=62:y=86:w=36:h=16:color=black:t=fill')]:
                ff(['-f','lavfi','-i','color=c=0xF1C79A:s=160x160','-vf','drawbox=x=40:y=48:w=12:h=12:color=black:t=fill,drawbox=x=108:y=48:w=12:h=12:color=black:t=fill,'+mouth,'-frames:v','1','-threads','1',str(path)])
            # Synthetic tone is explicitly NOT natural speech or ElevenLabs.
            ff(['-f','lavfi','-i','sine=frequency=200:duration=3','-c:a','pcm_s16le',str(audio)])
            p=plan_idea('شخصية توضيحية','draft')
            p['scenes'][0].update(route='character-2d',duration=3,audio=str(audio),cast={'reference':str(closed),'expression':str(opened),'name':'Synthetic actor'},shot='close')
            r=render('03-character-audio-fixture',p,sfx=True)
            if not any(l['kind']=='audio' for l in r['project']['layers']):raise RuntimeError('Expected independent audio layer')
        finally:
            for name,val in [('MANARAH_DB',old),('MANARAH_MOTION_RENDERER',old_renderer)]:
                if val is None:os.environ.pop(name,None)
                else:os.environ[name]=val
    report={'scope':'Offline integration fixtures, not creative quality or speed comparison. Synthetic source and tone; no paid calls.','samples':records}
    (out/'report.json').write_text(json.dumps(report,ensure_ascii=False,indent=2,allow_nan=False),encoding='utf-8')
    return report
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('output');a=p.parse_args()
    print(json.dumps(run_benchmarks(a.output),ensure_ascii=False))
