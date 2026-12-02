"""Isolated, optional local speech-recognition environment entry point."""
import json,sys,os
from pathlib import Path

def main():
    d=json.load(sys.stdin)
    model=d.get('model','small')
    if model not in ('tiny','base','small','medium'):raise ValueError('Unsupported model')
    from faster_whisper import WhisperModel
    storage=os.environ.get('MANARAH_STT_MODELS')
    engine=WhisperModel(model,device='cpu',compute_type='int8',download_root=storage)
    def stamp(t):
        ms=max(0,round(t*1000));return f'{ms//3600000:02}:{ms//60000%60:02}:{ms//1000%60:02},{ms%1000:03}'
    segments,_=engine.transcribe(d['path'],language=d.get('language') or None,vad_filter=True)
    text='\n\n'.join(f'{i}\n{stamp(s.start)} --> {stamp(s.end)}\n{s.text.strip()}' for i,s in enumerate(segments,1))
    p=Path(d['output'])
    with p.open('x',encoding='utf-8') as f:f.write(text+'\n' if text else '')
    return {'output':str(p)}
if __name__=='__main__':
    try:print(json.dumps({'ok':True,'value':main()},ensure_ascii=False))
    except Exception as e:print(json.dumps({'ok':False,'error':str(e)},ensure_ascii=False))
