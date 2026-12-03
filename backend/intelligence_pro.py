"""Semantic Video Intelligence v2 (with Speech Therapy Safety Guard),
Reference Style Engine, Manarah Brand Kit, and Shorts Studio v2."""
import contextlib
import copy
import json
import math
import os
import re
import sqlite3
import subprocess
import tempfile
import time
import uuid
from pathlib import Path
from engine import validate, silence, ff, probe, duration, video_info, tool, run
from intelligence import shot_times, vision_frame
from captions import read_srt, retime, save_srt
from timeline_bridge import render_v2, migrate_to_v2, _ass_color, _ass_ts
from production import inspect_media, new_output, finalize
from manarah_mastering import measure_audio


@contextlib.contextmanager
def _db():
    conn = sqlite3.connect(os.environ.get('MANARAH_DB', str(Path.home() / '.manarah-projects.sqlite')))
    try:
        conn.execute('CREATE TABLE IF NOT EXISTS style_profiles (id TEXT PRIMARY KEY, name TEXT NOT NULL, data TEXT NOT NULL, created REAL NOT NULL)')
        conn.execute('CREATE TABLE IF NOT EXISTS brand_kits (id TEXT PRIMARY KEY, name TEXT NOT NULL, data TEXT NOT NULL, updated REAL NOT NULL)')
        with conn:
            yield conn
    finally:
        conn.close()


DEFAULT_MANARAH_BRAND_KIT = {
    'id': 'manarah-official',
    'name': 'Manarah Official — هوية منارة التعليمية',
    'logoPath': '',
    'watermarkText': 'منارة | Manarah',
    'watermarkOpacity': 0.72,
    'watermarkPosition': 'top-right',
    'fontArabic': 'Segoe UI',
    'fontEnglish': 'Segoe UI',
    'bgColor': '#0E1B2A',
    'primaryColor': '#2EC4B6',
    'accentColor': '#F4A261',
    'textColor': '#F4F7FB',
    'introPath': '',
    'outroPath': '',
    'defaultVoiceId': '',
    'defaultPreset': 'landscape',
    'defaultLufs': -16.0,
    'defaultTemplateId': 'educational-explainer',
    'socialPresets': {
        'youtube': {'preset': 'landscape', 'targetLufs': -14.0},
        'reels': {'preset': 'portrait', 'targetLufs': -14.0},
        'linkedin': {'preset': 'square', 'targetLufs': -16.0},
        'therapy_course': {'preset': 'landscape', 'targetLufs': -18.0},
    },
}


def brand_kit_list():
    with _db() as conn:
        rows = conn.execute('SELECT data FROM brand_kits ORDER BY updated DESC').fetchall()
    kits = [json.loads(r[0]) for r in rows]
    if not any(k.get('id') == 'manarah-official' for k in kits):
        kits.insert(0, copy.deepcopy(DEFAULT_MANARAH_BRAND_KIT))
    return kits


def brand_kit_save(kit):
    if not isinstance(kit, dict):
        raise ValueError('Invalid brand kit')
    kid = re.sub(r'[^A-Za-z0-9_-]', '', str(kit.get('id') or f'brand-{uuid.uuid4().hex[:8]}'))[:48]
    name = str(kit.get('name', 'Custom Brand Kit')).strip()[:100]
    if not name:
        raise ValueError('Brand kit name required')
    merged = {**copy.deepcopy(DEFAULT_MANARAH_BRAND_KIT), **kit, 'id': kid, 'name': name}
    with _db() as conn:
        conn.execute(
            'INSERT INTO brand_kits(id,name,data,updated) VALUES(?,?,?,?) '
            'ON CONFLICT(id) DO UPDATE SET name=excluded.name, data=excluded.data, updated=excluded.updated',
            (kid, name, json.dumps(merged, ensure_ascii=False), time.time()),
        )
    return merged


def _frame_visual_metrics(path, start, end, samples=4):
    """Measure real luminance (YAVG) and saturation (SATAVG) across timeline range using FFmpeg signalstats."""
    d = max(0.2, end - start)
    y_vals, s_vals = [], []
    for i in range(max(1, min(8, samples))):
        t = start + d * (i + 0.5) / samples
        _, log = run([
            tool('ffmpeg'), '-hide_banner', '-nostdin', '-ss', f'{t:.3f}', '-i', str(path),
            '-frames:v', '1', '-vf', 'signalstats,metadata=mode=print', '-f', 'null', '-'
        ], timeout=30)
        ym = re.search(r'lavfi\.signalstats\.YAVG=([0-9.]+)', log)
        sm = re.search(r'lavfi\.signalstats\.SATAVG=([0-9.]+)', log)
        if ym:
            y_vals.append(float(ym.group(1)))
        if sm:
            s_vals.append(float(sm.group(1)))
    return {
        'avgLuminance': round(sum(y_vals) / len(y_vals), 1) if y_vals else 128.0,
        'avgSaturation': round(sum(s_vals) / len(s_vals), 1) if s_vals else 40.0,
        'sampleCount': len(y_vals),
    }


def semantic_analyze_pro(project, therapy_safe=True, vision_model='', speech=False, progress=lambda s: None):
    """Multi-level Semantic Video Analysis with Speech Therapy & Special Education Safety Guard."""
    clips = validate(project)
    if vision_model:
        if therapy_safe:raise PermissionError('Cloud frame review blocked for therapy-safe projects')
        if vision_model!='codex-vision' or len(clips)>8:raise ValueError('Cloud frame review supports at most 8 clips per operation')
    clip_reports = []
    cut_suggestions = []
    motion_cues = []
    zoom_cues = []
    broll_cues = []
    protected_spans = []
    offset = 0.0

    for i, (p, a, b, has_audio) in enumerate(clips):
        progress(f'Semantic analysis: clip {i+1}/{len(clips)}')
        cuts = shot_times(p, a, b)
        silences = [[max(a, s), min(b, e)] for s, e in silence(p, threshold=-36, minimum=0.65) if e > a and s < b] if has_audio else []
        visual = _frame_visual_metrics(p, a, b, samples=3)
        audio_m = measure_audio(p) if has_audio else {'has_audio': False, 'measurable': False}

        # Therapy Safety Guard: protect therapeutic wait pauses (1.0-4.5s) and avoid aggressive cutting
        safe_silences = []
        for s0, s1 in silences:
            span = round(s1 - s0, 2)
            if therapy_safe and 0.9 <= span <= 4.5:
                protected_spans.append({
                    'clipIndex': i,
                    'start': round(s0, 2),
                    'end': round(s1, 2),
                    'duration': span,
                    'reason': 'Protected therapeutic wait-time pause / speech modeling interval (Therapy Safety Guard active).',
                })
            elif span >= (4.6 if therapy_safe else 1.2):
                safe_silences.append([round(s0, 2), round(s1, 2)])
                cut_suggestions.append({
                    'clipIndex': i,
                    'start': round(s0, 2),
                    'end': round(s1, 2),
                    'action': 'trim_dead_air',
                    'confidence': 0.85,
                })

        # Suggest visual explanation / zoom cues on long continuous static stretches (> 8s without a shot change)
        pts = [a] + cuts + [b]
        for lo, hi in zip(pts, pts[1:]):
            if hi - lo >= 7.0:
                mid = round(offset + (lo - a) + (hi - lo) * 0.45, 2)
                zoom_cues.append({'time': mid, 'scale': 1.08, 'reason': 'Long static shot (>7s); gentle punch-in improves retention.'})
                motion_cues.append({'time': round(offset + (lo - a) + 1.5, 2), 'templateId': 'lower-third', 'reason': 'Visual anchor for extended explanation.'})
            if hi - lo >= 12.0:
                broll_cues.append({'time': round(offset + (lo - a) + 5.0, 2), 'duration': 3.5, 'reason': 'Insert illustrative B-roll or educational diagram.'})

        vis_obs = []
        if vision_model:
            from cloud_vision import observe
            vis_obs=observe(p,[a+(b-a)*.25,a+(b-a)*.75])

        clip_reports.append({
            'index': i,
            'path': str(p),
            'start': a,
            'end': b,
            'duration': round(b - a, 2),
            'shotChanges': cuts,
            'silences': silences,
            'safeToCutSilences': safe_silences,
            'visualMetrics': visual,
            'audioMetrics': audio_m,
            'visualObservations': vis_obs,
            'lightingAdvice': 'Underexposed — increase brightness/gamma slightly.' if visual['avgLuminance'] < 65 else ('Overexposed — lower brightness slightly.' if visual['avgLuminance'] > 205 else 'Exposure balanced.'),
        })
        offset += (b - a)

    return {
        'therapySafeGuard': bool(therapy_safe),
        'totalDuration': round(offset, 2),
        'clips': clip_reports,
        'editingPlan': {
            'cutSuggestions': cut_suggestions,
            'protectedTherapeuticSpans': protected_spans,
            'motionGraphicsSuggestions': motion_cues,
            'zoomSuggestions': zoom_cues,
            'brollSuggestions': broll_cues,
        },
        'note': 'Source footage is never modified automatically. Approve edits before applying.',
    }


def analyze_reference_style(path, name='', save=False):
    """Analyze a reference video's editing rhythm, shot lengths, luminance/color profile & audio dynamics."""
    p = Path(path).resolve(strict=True)
    report = inspect_media(p)
    d = report['duration']
    cuts = shot_times(p, 0, d)
    points = [0.0] + cuts + [d]
    shot_lengths = [round(b - a, 2) for a, b in zip(points, points[1:]) if b - a > 0.05]
    asl = round(sum(shot_lengths) / max(1, len(shot_lengths)), 2)
    visual = _frame_visual_metrics(p, 0, d, samples=4)
    audio = measure_audio(p) if report['has_audio'] else {'has_audio': False, 'measurable': False}

    pacing = 'fast-social' if asl < 2.8 else ('dynamic-educational' if asl < 6.5 else 'calm-cinematic')
    recommended_grade = {
        'enabled': True,
        'contrast': 1.08 if visual['avgLuminance'] > 90 else 1.04,
        'saturation': round(max(0.85, min(1.25, visual['avgSaturation'] / 45.0)), 2),
        'brightness': 0.0,
        'vignette': 0.15 if pacing == 'calm-cinematic' else 0.05,
    }
    profile = {
        'id': uuid.uuid4().hex[:12],
        'name': str(name or p.stem)[:80],
        'aspect': f"{report['width']}x{report['height']}",
        'duration': round(d, 2),
        'shotCount': len(shot_lengths),
        'averageShotLengthSec': asl,
        'pacingClass': pacing,
        'cutCadencePerMin': round((len(cuts) / max(1.0, d)) * 60.0, 1),
        'visualProfile': visual,
        'audioDynamics': audio,
        'recommendedColorGrade': recommended_grade,
        'recommendedTransition': 'fade' if pacing == 'calm-cinematic' else 'dissolve',
        'note': 'Extracted general editing & color style metrics only. No copyrighted footage or assets copied.',
    }
    if save:
        with _db() as conn:
            conn.execute(
                'INSERT INTO style_profiles(id,name,data,created) VALUES(?,?,?,?)',
                (profile['id'], profile['name'], json.dumps(profile, ensure_ascii=False), time.time()),
            )
    return profile


def list_style_profiles():
    with _db() as conn:
        rows = conn.execute('SELECT data FROM style_profiles ORDER BY created DESC LIMIT 50').fetchall()
    return [json.loads(r[0]) for r in rows]


def _animated_arabic_captions_ass(cues, w, h, primary_hex='#2EC4B6', accent_hex='#FBBF24'):
    """Build animated Arabic RTL ASS subtitles for Shorts/Reels with bold box & pop animation."""
    sz = max(34, min(w, h) // 17)
    fg = _ass_color('#FFFFFF', 0)
    outline = _ass_color('#0A101C', 20)
    back = _ass_color('#0A101C', 110)
    lines = [
        '[Script Info]', 'ScriptType: v4.00+', f'PlayResX: {w}', f'PlayResY: {h}', 'WrapStyle: 0',
        '[V4+ Styles]',
        'Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding',
        f'Style: ShortCap,Segoe UI,{sz},{fg},{_ass_color(accent_hex,0)},{outline},{back},-1,0,0,0,100,100,0,0,1,4,2,2,48,48,{int(h*0.14)},1',
        '[Events]',
        'Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text',
    ]
    for c in cues:
        txt = str(c['text']).replace('\\', '／').replace('{', '(').replace('}', ')').replace('\n', '\\N')
        lines.append(
            f"Dialogue: 2,{_ass_ts(c['start'])},{_ass_ts(c['end'])},ShortCap,,0,0,0,,{{\\fscx88\\fscy88\\t(0,140,\\fscx100\\fscy100)\\fad(90,90)}}{txt}"
        )
    return '\n'.join(lines) + '\n'


def export_short_pro(source, subtitles, start, end, output, preset='portrait', fit='cover', focus=0.5, brand_title='', progress=lambda s: None):
    """Export vertical/square/4:5 Short with Arabic animated ASS captions and brand header."""
    if preset not in ('portrait', 'square', 'social_4_5'):
        raise ValueError('Short preset must be portrait, square, or social_4_5')
    p = Path(source).resolve(strict=True)
    out = new_output(output)
    d = duration(video_info(p))
    a, b = float(start), float(end)
    if not all(map(math.isfinite, (a, b))) or not 0 <= a < b <= d + 0.02 or not 1 <= b - a <= 90:
        raise ValueError('Invalid short range (1–90s)')
    cues = retime(read_srt(subtitles), [(a, b)]) if subtitles else []
    from timeline_bridge import EXTENDED_PRESETS
    w, h = EXTENDED_PRESETS[preset]

    with tempfile.TemporaryDirectory(dir=out.parent, prefix='short-pro-') as tmp:
        tdir = Path(tmp)
        vf = []
        if fit == 'cover':
            vf.append(f'scale={w}:{h}:force_original_aspect_ratio=increase:force_divisible_by=2,crop={w}:{h}:(iw-ow)*{float(focus):.3f}:(ih-oh)/2,setsar=1,fps=30')
        else:
            vf.append(f'scale={w}:{h}:force_original_aspect_ratio=decrease:force_divisible_by=2,pad={w}:{h}:(ow-iw)/2:(oh-ih)/2,setsar=1,fps=30')
        if cues:
            (tdir / 'caps.ass').write_text(_animated_arabic_captions_ass(cues, w, h), encoding='utf-8')
            vf.append('ass=caps.ass')
        if brand_title:
            from engine import ass_title
            (tdir / 'brand.ass').write_text(ass_title(brand_title, w, h), encoding='utf-8')
            vf.append('ass=brand.ass')

        has_audio = any(s['codec_type'] == 'audio' for s in video_info(p)['streams'])
        args = ['-ss', f'{a:.4f}', '-i', str(p)]
        if not has_audio:
            args += ['-f', 'lavfi', '-i', 'anullsrc=r=48000:cl=stereo']
        temp_mp4 = tdir / 'short.mp4'
        progress(f'Rendering {preset} Short with animated Arabic captions')
        ff(args + [
            '-t', f'{b-a:.4f}',
            '-map', '0:v:0', '-map', '0:a:0' if has_audio else '1:a:0',
            '-vf', ','.join(vf),
            '-c:v', 'libx264', '-preset', 'veryfast', '-crf', '18', '-pix_fmt', 'yuv420p',
            '-c:a', 'aac', '-ar', '48000', '-b:a', '192k', '-movflags', '+faststart',
            str(temp_mp4),
        ], tdir)
        res = finalize(temp_mp4, out)
        return {**res, 'preset': preset, 'width': w, 'height': h, 'captionCount': len(cues), 'review': inspect_media(out)}
