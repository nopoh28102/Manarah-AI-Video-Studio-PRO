"""Measured loudness, conservative automated repair, and hardware encoder verification."""
import json, math, re, tempfile
from pathlib import Path
from engine import tool, run, ff, probe, duration, video_info
from production import new_output, finalize

def measure_audio(path):
    info=video_info(path)
    if not any(s['codec_type']=='audio' for s in info['streams']):
        return {'has_audio':False,'measurable':False}
    _,log=run([tool('ffmpeg'),'-hide_banner','-nostdin','-i',str(path),'-vn','-af','loudnorm=I=-16:TP=-1.5:LRA=11:print_format=json','-f','null','-'],timeout=1800)
    matches=re.findall(r'\{[^{}]*"input_i"[^{}]*\}',log,re.S)
    if not matches:raise RuntimeError('FFmpeg loudness measurement missing')
    raw=json.loads(matches[-1]); values={}
    for k in ('input_i','input_tp','input_lra','input_thresh','target_offset'):
        v=float(raw[k]);values[k]=v if math.isfinite(v) else None
    return {'has_audio':True,'measurable':all(v is not None for v in values.values()),**values}

def mastering(path,output,progress=lambda x:None):
    """One bounded two-pass audio correction; preserve image stream and timeline."""
    p=Path(path).resolve(strict=True);out=new_output(output)
    progress('Measuring integrated loudness and true peak')
    before=measure_audio(p)
    if not before['measurable']:raise ValueError('No measurable audio; intentional silence is not repaired')
    with tempfile.TemporaryDirectory(dir=out.parent,prefix='master-') as d:
        tmp=Path(d)/'master.mp4'
        opts='loudnorm=I=-16:TP=-1.5:LRA=11:linear=true:print_format=summary'
        for key,field in [('measured_I','input_i'),('measured_TP','input_tp'),('measured_LRA','input_lra'),('measured_thresh','input_thresh'),('offset','target_offset')]:
            opts+=f':{key}={before[field]}'
        progress('Normalizing audio; copying image stream without re-encoding')
        # MP4 may be incompatible with arbitrary source codecs; do not silently re-encode.
        ff(['-i',str(p),'-map','0:v:0','-map','0:a:0','-c:v','copy','-af',opts,'-c:a','aac','-ar','48000','-b:a','192k','-movflags','+faststart',str(tmp)])
        after=measure_audio(tmp)
        if not after['measurable']:raise RuntimeError('Repaired audio not measurable')
        original=duration(probe(p));actual=duration(probe(tmp))
        if abs(actual-original)>.25:raise RuntimeError('Audio mastering changed duration')
        report=finalize(tmp,out)
        return {**report,'before':before,'after':after,'target_lufs':-16,'target_true_peak_dbtp':-1.5,'within_tolerance':abs(after['input_i']+16)<=1.5 and after['input_tp']<=-.7,'note':'Technical audio mastering only; no aesthetic repair or automatic deletion of silent/static scenes.'}

def encoder_inventory(progress=lambda x:None):
    """Actually encode a few frames, not just test presence in ffmpeg -encoders."""
    encoders=['libx264','h264_nvenc','h264_qsv','h264_amf']
    result={}
    for enc in encoders:
        progress('Checking '+enc)
        try:
            run([tool('ffmpeg'),'-v','error','-nostdin','-f','lavfi','-i','color=blue:s=320x240:r=30:d=0.25','-vf','format=nv12' if enc!='libx264' else 'format=yuv420p','-c:v',enc,'-f','null','-'],timeout=25)
            result[enc]={'available':True}
        except Exception as e:result[enc]={'available':False,'reason':str(e)[-400:]}
    return result

def transcode_hardware(source,output,encoder,progress=lambda x:None):
    """Hardware-assisted final transcode only; does not accelerate all composition filters."""
    if encoder not in ('libx264','h264_nvenc','h264_qsv','h264_amf'):raise ValueError('Unknown encoder')
    p=Path(source).resolve(strict=True);out=new_output(output);info=video_info(p)
    with tempfile.TemporaryDirectory(dir=out.parent,prefix='encode-') as d:
        tmp=Path(d)/'encoded.mp4';progress('Encoding with '+encoder)
        options={'libx264':['-preset','medium','-crf','19'],'h264_nvenc':['-preset','p5','-cq','19','-b:v','0'],'h264_qsv':['-global_quality','19'],'h264_amf':['-quality','quality','-rc','cqp','-qp_i','19','-qp_p','21']}[encoder]
        ff(['-i',str(p),'-map','0:v:0','-map','0:a?','-vf','pad=ceil(iw/2)*2:ceil(ih/2)*2,format='+('yuv420p' if encoder=='libx264' else 'nv12'),'-c:v',encoder,*options,'-c:a','aac','-movflags','+faststart',str(tmp)])
        if abs(duration(probe(tmp))-duration(info))>.25:raise RuntimeError('Transcode duration mismatch')
        return {**finalize(tmp,out),'encoder':encoder}
