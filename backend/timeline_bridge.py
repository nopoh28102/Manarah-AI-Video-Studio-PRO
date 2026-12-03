"""Universal Timeline Bridge v2: Schema v2, OTIO interchange, Bezier keyframes,
non-destructive NLE compositing, waveforms, thumbnails, proxies, and audio DSP."""
import base64
import copy
import json
import math
import os
import re
import shutil
import struct
import subprocess
import tempfile
import uuid
import wave
from pathlib import Path
from engine import PRESETS, ff, probe, duration, video_info, tool, run, measurable_loudness
from production import new_output, finalize

SCHEMA_VERSION = 2

EXTENDED_PRESETS = {
    **PRESETS,
    'social_4_5': (1080, 1350),
    'cinema_4k': (4096, 2160),
}

TRACK_KINDS = (
    'video', 'audio', 'text', 'subtitle', 'motion',
    'image', 'character', 'adjustment', 'effects', 'nested'
)

LAYER_KINDS = (
    'overlay', 'audio', 'text', 'motion', 'image',
    'character', 'adjustment', 'effect'
)

TRANSITION_TYPES = (
    'none', 'fade', 'dissolve', 'fadeblack', 'wipeleft',
    'wiperight', 'slideleft', 'slideright', 'smoothleft', 'smoothright', 'circleopen'
)

AUDIO_PLATFORM_PRESETS = {
    'youtube': {'targetLufs': -14.0, 'truePeak': -1.0, 'lra': 11.0, 'label': 'YouTube / Web (-14 LUFS)'},
    'broadcast': {'targetLufs': -16.0, 'truePeak': -1.5, 'lra': 11.0, 'label': 'Broadcast / Podcast (-16 LUFS)'},
    'reels': {'targetLufs': -14.0, 'truePeak': -1.0, 'lra': 9.0, 'label': 'Reels / Shorts / TikTok (-14 LUFS)'},
    'therapy': {'targetLufs': -18.0, 'truePeak': -1.5, 'lra': 7.0, 'label': 'Speech Therapy Clear (-18 LUFS)'},
    'cinema': {'targetLufs': -23.0, 'truePeak': -2.0, 'lra': 15.0, 'label': 'EBU R128 / Cinema (-23 LUFS)'},
}

DEFAULT_TRACKS = [
    {'id': 'trk-video-1', 'kind': 'video', 'name': 'Video 1', 'order': 0, 'muted': False, 'solo': False, 'locked': False, 'visible': True, 'volume': 1.0, 'pan': 0.0},
    {'id': 'trk-motion-1', 'kind': 'motion', 'name': 'Motion / Overlay', 'order': 1, 'muted': False, 'solo': False, 'locked': False, 'visible': True, 'volume': 1.0, 'pan': 0.0},
    {'id': 'trk-char-1', 'kind': 'character', 'name': 'Characters', 'order': 2, 'muted': False, 'solo': False, 'locked': False, 'visible': True, 'volume': 1.0, 'pan': 0.0},
    {'id': 'trk-text-1', 'kind': 'text', 'name': 'Text & Titles', 'order': 3, 'muted': False, 'solo': False, 'locked': False, 'visible': True, 'volume': 1.0, 'pan': 0.0},
    {'id': 'trk-sub-1', 'kind': 'subtitle', 'name': 'Subtitles', 'order': 4, 'muted': False, 'solo': False, 'locked': False, 'visible': True, 'volume': 1.0, 'pan': 0.0},
    {'id': 'trk-adj-1', 'kind': 'adjustment', 'name': 'Adjustment / FX', 'order': 5, 'muted': False, 'solo': False, 'locked': False, 'visible': True, 'volume': 1.0, 'pan': 0.0},
    {'id': 'trk-audio-1', 'kind': 'audio', 'name': 'Audio / Narration', 'order': 6, 'muted': False, 'solo': False, 'locked': False, 'visible': True, 'volume': 1.0, 'pan': 0.0},
]

DEFAULT_COLOR_GRADE = {
    'enabled': False,
    'brightness': 0.0,   # -0.5..0.5
    'contrast': 1.0,     # 0.5..2.0
    'saturation': 1.0,   # 0.0..2.5
    'gamma': 1.0,        # 0.5..2.0
    'temperature': 0.0,  # -0.5..0.5 (warm/cool)
    'tint': 0.0,         # -0.5..0.5 (green/magenta)
    'vignette': 0.0,     # 0.0..1.0
    'lutPath': '',
    'lutIntensity': 1.0,
}

DEFAULT_AUDIO_MASTER = {
    'platformPreset': 'broadcast',
    'targetLufs': -16.0,
    'truePeak': -1.5,
    'lra': 11.0,
    'eqLow': 0.0,        # dB -12..12 at 120Hz
    'eqMid': 0.0,        # dB -12..12 at 1500Hz
    'eqHigh': 0.0,       # dB -12..12 at 8000Hz
    'deEsser': False,
    'compressor': True,
    'noiseReduction': True,
    'echoReduction': False,
    'limiter': True,
    'ducking': False,
    'duckingDepth': 0.45,
}


def _finite(val, default, lo, hi):
    try:
        v = float(val)
    except (TypeError, ValueError):
        return float(default)
    if not math.isfinite(v):
        return float(default)
    return max(lo, min(hi, v))


def cubic_bezier(t, x1, y1, x2, y2):
    """Evaluate 1D cubic-bezier easing curve for progress t in [0, 1]."""
    t = max(0.0, min(1.0, float(t)))
    if t <= 0.0:
        return 0.0
    if t >= 1.0:
        return 1.0
    # Newton-Raphson solve for parameter u where BezierX(u) = t
    u = t
    for _ in range(8):
        bx = 3 * (1 - u) ** 2 * u * x1 + 3 * (1 - u) * u ** 2 * x2 + u ** 3
        dx = 3 * (1 - u) ** 2 * x1 + 6 * (1 - u) * u * (x2 - x1) + 3 * u ** 2 * (1 - x2)
        if abs(bx - t) < 1e-6 or abs(dx) < 1e-7:
            break
        u = max(0.0, min(1.0, u - (bx - t) / dx))
    return 3 * (1 - u) ** 2 * u * y1 + 3 * (1 - u) * u ** 2 * y2 + u ** 3


def ease_value(t, easing='linear', bezier=None):
    t = max(0.0, min(1.0, float(t)))
    if easing == 'ease-in':
        return cubic_bezier(t, 0.42, 0.0, 1.0, 1.0)
    if easing == 'ease-out':
        return cubic_bezier(t, 0.0, 0.0, 0.58, 1.0)
    if easing == 'ease-in-out':
        return cubic_bezier(t, 0.42, 0.0, 0.58, 1.0)
    if easing == 'cubic-bezier' and isinstance(bezier, (list, tuple)) and len(bezier) == 4:
        return cubic_bezier(t, float(bezier[0]), float(bezier[1]), float(bezier[2]), float(bezier[3]))
    return t


def interpolate_keyframes(keyframes, prop, local_time, default_val):
    """Evaluate keyframed scalar property at local_time (seconds)."""
    pts = [
        k for k in (keyframes or [])
        if isinstance(k, dict) and k.get('property') == prop and isinstance(k.get('time'), (int, float))
    ]
    if not pts:
        return float(default_val)
    pts.sort(key=lambda k: float(k['time']))
    if local_time <= pts[0]['time']:
        return float(pts[0]['value'])
    if local_time >= pts[-1]['time']:
        return float(pts[-1]['value'])
    for a, b in zip(pts, pts[1:]):
        ta, tb = float(a['time']), float(b['time'])
        if ta <= local_time <= tb:
            span = tb - ta
            if span <= 1e-6:
                return float(b['value'])
            frac = (local_time - ta) / span
            eased = ease_value(frac, a.get('easing', 'linear'), a.get('bezier'))
            return float(a['value']) + (float(b['value']) - float(a['value'])) * eased
    return float(default_val)


def migrate_to_v2(project):
    """Losslessly upgrade any Alpha v1 project to Universal Timeline Bridge Schema v2."""
    p = copy.deepcopy(project) if isinstance(project, dict) else {}
    p['schemaVersion'] = SCHEMA_VERSION
    p.setdefault('id', uuid.uuid4().hex[:16])
    p.setdefault('fps', 30)
    p.setdefault('preset', 'landscape')
    p.setdefault('fit', 'contain')
    p.setdefault('focus', 0.5)
    p.setdefault('title', '')
    p.setdefault('grade', False)
    p.setdefault('clean_audio', True)
    p.setdefault('music_volume', 0.12)
    p.setdefault('proxyEnabled', False)
    p.setdefault('renderCacheEnabled', False)
    p.setdefault('gpuCompositingEnabled', False)
    p.setdefault('proxyMap', {})
    p.setdefault('nestedCompositions', {})
    p.setdefault('assetDependencies', [])
    p.setdefault('markers', [])

    if not isinstance(p.get('tracks'), list) or not p['tracks']:
        p['tracks'] = copy.deepcopy(DEFAULT_TRACKS)

    cg = copy.deepcopy(DEFAULT_COLOR_GRADE)
    if isinstance(p.get('colorGrade'), dict):
        cg.update(p['colorGrade'])
    if p.get('grade') and not cg.get('enabled'):
        cg['enabled'] = True
        cg['contrast'] = 1.05
        cg['saturation'] = 1.08
        cg['brightness'] = 0.01
    p['colorGrade'] = cg

    am = copy.deepcopy(DEFAULT_AUDIO_MASTER)
    if isinstance(p.get('audioMaster'), dict):
        am.update(p['audioMaster'])
    p['audioMaster'] = am

    clips = []
    for idx, c in enumerate(p.get('clips', [])):
        if not isinstance(c, dict):
            continue
        item = copy.deepcopy(c)
        item.setdefault('id', f'clip-{idx+1}-{uuid.uuid4().hex[:6]}')
        item.setdefault('trackId', 'trk-video-1')
        item['speed'] = _finite(item.get('speed', 1.0), 1.0, 0.25, 4.0)
        item['reverse'] = bool(item.get('reverse', False))
        item['freezeFrame'] = _finite(item.get('freezeFrame', 0.0), 0.0, 0.0, 30.0)
        item['volume'] = _finite(item.get('volume', 1.0), 1.0, 0.0, 2.0)
        item['fadeIn'] = _finite(item.get('fadeIn', 0.0), 0.0, 0.0, 10.0)
        item['fadeOut'] = _finite(item.get('fadeOut', 0.0), 0.0, 0.0, 10.0)
        item.setdefault('transform', {'x': 0.0, 'y': 0.0, 'scaleX': 1.0, 'scaleY': 1.0, 'rotation': 0.0, 'opacity': 1.0})
        item.setdefault('keyframes', [])
        clips.append(item)
    p['clips'] = clips

    layers = []
    for idx, l in enumerate(p.get('layers', [])):
        if not isinstance(l, dict):
            continue
        item = copy.deepcopy(l)
        item.setdefault('id', f'layer-{idx+1}-{uuid.uuid4().hex[:6]}')
        kind = item.get('kind', 'overlay')
        default_track = {
            'audio': 'trk-audio-1',
            'text': 'trk-text-1',
            'character': 'trk-char-1',
            'adjustment': 'trk-adj-1',
            'effect': 'trk-adj-1',
        }.get(kind, 'trk-motion-1')
        item.setdefault('trackId', default_track)
        item.setdefault('visible', True)
        item.setdefault('locked', False)
        item.setdefault('muted', False)
        item.setdefault('opacity', 1.0)
        item.setdefault('rotation', 0.0)
        item.setdefault('keyframes', [])
        layers.append(item)
    p['layers'] = layers
    return p


def effective_clip_duration(clip):
    base = max(0.0, float(clip['end']) - float(clip['start']))
    speed = _finite(clip.get('speed', 1.0), 1.0, 0.25, 4.0)
    freeze = _finite(clip.get('freezeFrame', 0.0), 0.0, 0.0, 30.0)
    return base / speed + freeze


def timeline_total_duration(project):
    clips = project.get('clips', [])
    if not clips:
        return 0.0
    total = 0.0
    for i, c in enumerate(clips):
        dur = effective_clip_duration(c)
        tr = c.get('transitionIn')
        overlap = 0.0
        if i > 0 and isinstance(tr, dict) and tr.get('type', 'none') in TRANSITION_TYPES and tr.get('type', 'none') != 'none':
            overlap = min(_finite(tr.get('duration', 0.5), 0.5, 0.05, 3.0), dur * 0.45, total * 0.45)
        total += max(0.05, dur - overlap)
    return round(total, 4)


def _atempo_chain(speed):
    """Build chained FFmpeg atempo filters for speeds in [0.25, 4.0]."""
    filters = []
    s = float(speed)
    while s > 2.0:
        filters.append('atempo=2.0')
        s /= 2.0
    while s < 0.5:
        filters.append('atempo=0.5')
        s /= 0.5
    if abs(s - 1.0) > 1e-4:
        filters.append(f'atempo={s:.5f}')
    return filters


def _color_grade_filters(cg):
    """Convert non-destructive colorGrade dict into FFmpeg video filter list."""
    if not isinstance(cg, dict) or not cg.get('enabled'):
        return []
    vf = []
    b = _finite(cg.get('brightness', 0.0), 0.0, -0.5, 0.5)
    c = _finite(cg.get('contrast', 1.0), 1.0, 0.5, 2.0)
    s = _finite(cg.get('saturation', 1.0), 1.0, 0.0, 2.5)
    g = _finite(cg.get('gamma', 1.0), 1.0, 0.5, 2.0)
    if any(abs(x - d) > 1e-4 for x, d in ((b, 0.0), (c, 1.0), (s, 1.0), (g, 1.0))):
        vf.append(f'eq=brightness={b:.4f}:contrast={c:.4f}:saturation={s:.4f}:gamma={g:.4f}')
    temp = _finite(cg.get('temperature', 0.0), 0.0, -0.5, 0.5)
    tint = _finite(cg.get('tint', 0.0), 0.0, -0.5, 0.5)
    if abs(temp) > 1e-4 or abs(tint) > 1e-4:
        rs = max(-0.5, min(0.5, temp * 0.4))
        bs = max(-0.5, min(0.5, -temp * 0.4))
        gs = max(-0.5, min(0.5, -tint * 0.35))
        vf.append(f'colorbalance=rs={rs:.4f}:gs={gs:.4f}:bs={bs:.4f}')
    vig = _finite(cg.get('vignette', 0.0), 0.0, 0.0, 1.0)
    if vig > 0.01:
        angle = 0.25 + vig * 0.95
        vf.append(f'vignette=angle={angle:.4f}')
    lut = str(cg.get('lutPath', '') or '').strip()
    if lut:
        lp = Path(lut).resolve(strict=True)
        if lp.suffix.lower() not in ('.cube', '.3dl'):
            raise ValueError('LUT must be .cube or .3dl')
        escaped = str(lp).replace('\\', '/').replace(':', '\\:')
        vf.append(f"lut3d=file='{escaped}'")
    return vf


def _audio_dsp_filters(am, clean_audio=True):
    """Build safe FFmpeg 8.0.1-compatible audio DSP chain (never combines afftdn + apad)."""
    if not isinstance(am, dict):
        am = DEFAULT_AUDIO_MASTER
    af = []
    if clean_audio or am.get('noiseReduction'):
        af.extend(['highpass=f=70', 'lowpass=f=14500', 'afftdn=nf=-25'])
    if am.get('echoReduction'):
        af.append('agate=threshold=0.015:ratio=2.5:attack=15:release=180')
    eq_low = _finite(am.get('eqLow', 0.0), 0.0, -12.0, 12.0)
    eq_mid = _finite(am.get('eqMid', 0.0), 0.0, -12.0, 12.0)
    eq_high = _finite(am.get('eqHigh', 0.0), 0.0, -12.0, 12.0)
    if abs(eq_low) > 0.1:
        af.append(f'equalizer=f=120:t=q:w=1.0:g={eq_low:.2f}')
    if abs(eq_mid) > 0.1:
        af.append(f'equalizer=f=1500:t=q:w=1.2:g={eq_mid:.2f}')
    if abs(eq_high) > 0.1:
        af.append(f'equalizer=f=8000:t=q:w=1.0:g={eq_high:.2f}')
    if am.get('deEsser'):
        af.append('equalizer=f=6800:t=q:w=2.5:g=-4.5')
    if clean_audio or am.get('compressor'):
        af.append('acompressor=threshold=0.125:ratio=2.5:attack=12:release=140')
    if am.get('limiter', True):
        af.append('alimiter=limit=0.95')
    return af


def _ass_color(hex_color, alpha=0):
    raw = str(hex_color or '#FFFFFF').lstrip('#')
    if len(raw) != 6 or not re.fullmatch(r'[0-9A-Fa-f]{6}', raw):
        raw = 'FFFFFF'
    r, g, b = raw[0:2], raw[2:4], raw[4:6]
    a = f'{max(0, min(255, int(alpha))):02X}'
    return f'&H{a}{b}{g}{r}'


def _ass_ts(sec):
    cs = max(0, round(float(sec) * 100))
    return f'{cs // 360000}:{cs // 6000 % 60:02}:{cs // 100 % 60:02}.{cs % 100:02}'


def _build_text_layers_ass(text_layers, w, h):
    """Build UTF-8 ASS script for timed Arabic RTL & English text layers."""
    lines = [
        '[Script Info]',
        'ScriptType: v4.00+',
        f'PlayResX: {w}',
        f'PlayResY: {h}',
        'WrapStyle: 0',
        '[V4+ Styles]',
        'Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding',
    ]
    events = [
        '[Events]',
        'Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text',
    ]
    for idx, layer in enumerate(text_layers):
        style_name = f'Txt{idx}'
        font = re.sub(r'[^A-Za-z0-9 _-]', '', str(layer.get('fontFamily', 'Segoe UI')))[:40] or 'Arial'
        size = int(_finite(layer.get('fontSize', max(28, h // 18)), 42, 14, 240))
        fg = _ass_color(layer.get('color', '#FFFFFF'), 0)
        bg_hex = layer.get('bgColor', '')
        border_style = 3 if bg_hex else 1
        bg = _ass_color(bg_hex or '#101622', 90 if bg_hex else 140)
        lines.append(
            f'Style: {style_name},{font},{size},{fg},{fg},{bg},{bg},-1,0,0,0,100,100,0,0,{border_style},4,1,5,36,36,36,1'
        )
        start = _finite(layer.get('start', 0), 0, 0, 86400)
        dur = _finite(layer.get('duration', 3), 3, 0.1, 86400)
        x = int(_finite(layer.get('x', 0.5), 0.5, 0.05, 0.95) * w)
        y = int(_finite(layer.get('y', 0.82), 0.82, 0.05, 0.95) * h)
        text = str(layer.get('text', '')).replace('\\', '／').replace('{', '(').replace('}', ')').replace('\r', '').replace('\n', '\\N')[:400]
        anim = layer.get('animation', 'fade')
        if anim == 'slide-up':
            tag = f'\\move({x},{min(h-20, y+36)},{x},{y},0,450)\\fad(280,280)'
        elif anim == 'pop':
            tag = f'\\pos({x},{y})\\fscx80\\fscy80\\t(0,220,\\fscx100\\fscy100)\\fad(180,240)'
        else:
            tag = f'\\pos({x},{y})\\fad(300,300)'
        events.append(f'Dialogue: {idx+1},{_ass_ts(start)},{_ass_ts(start+dur)},{style_name},,0,0,0,,{{{tag}}}{text}')
    return '\n'.join(lines + events) + '\n'


def _track_state(project, track_id):
    for t in project.get('tracks', []):
        if t.get('id') == track_id:
            return t
    return {'muted': False, 'solo': False, 'visible': True, 'volume': 1.0}


def render_v2(project, output, encoder='libx264', progress=lambda s: None):
    """Full non-destructive Universal Timeline Bridge v2 renderer."""
    if encoder not in ('libx264', 'h264_qsv', 'h264_nvenc', 'h264_amf'):
        raise ValueError('Unsupported encoder')
    p = migrate_to_v2(project)
    if p['preset'] not in EXTENDED_PRESETS:
        raise ValueError('Invalid preset')
    w, h = EXTENDED_PRESETS[p['preset']]
    fps = int(p.get('fps', 30))
    if fps not in (24, 25, 30, 60):
        fps = 30
    clips = p['clips']
    if not 1 <= len(clips) <= 200:
        raise ValueError('Project requires 1–200 clips')
    out = new_output(output)
    fit = p.get('fit', 'contain')
    focus = _finite(p.get('focus', 0.5), 0.5, 0.0, 1.0)
    music = Path(p['music']).resolve(strict=True) if p.get('music') else None
    subs = Path(p['subtitles']).resolve(strict=True) if p.get('subtitles') else None
    gain = _finite(p.get('music_volume', 0.12), 0.12, 0.0, 1.0)

    # Check source overwrite protection
    src_paths = [Path(c['path']).resolve(strict=True) for c in clips]
    if out in src_paths + [music, subs]:
        raise ValueError('Cannot overwrite source media')

    any_solo_audio = any(t.get('solo') and t.get('kind') == 'audio' for t in p['tracks'])
    am = p['audioMaster']
    target_lufs = _finite(am.get('targetLufs', -16.0), -16.0, -30.0, -6.0)
    target_tp = _finite(am.get('truePeak', -1.5), -1.5, -6.0, -0.1)
    target_lra = _finite(am.get('lra', 11.0), 11.0, 1.0, 20.0)
    loudnorm_filter = f'loudnorm=I={target_lufs:.1f}:TP={target_tp:.1f}:LRA={target_lra:.1f}'
    cache_hits=cache_misses=0
    gpu_report={'status':'disabled','layers':0}
    use_cache=p.get('renderCacheEnabled') is True
    from render_cache import fingerprint,copy_cached,store

    with tempfile.TemporaryDirectory(prefix='manarah-v2-', dir=out.parent) as folder:
        tmp = Path(folder)
        rendered_clips = []
        rendered_durations = []
        any_audio = False

        for i, c in enumerate(clips):
            progress(f'Rendering clip {i+1}/{len(clips)}')
            src = Path(c['path']).resolve(strict=True)
            info = video_info(src)
            src_dur = duration(info)
            a = _finite(c.get('start', 0.0), 0.0, 0.0, src_dur)
            b = _finite(c.get('end', src_dur), src_dur, a + 0.15, src_dur + 0.02)
            b = min(b, src_dur)
            if b - a < 0.15:
                raise ValueError(f'Clip {i+1} too short')
            has_audio = any(s['codec_type'] == 'audio' for s in info['streams'])
            trk = _track_state(p, c.get('trackId', 'trk-video-1'))
            speed = _finite(c.get('speed', 1.0), 1.0, 0.25, 4.0)
            reverse = bool(c.get('reverse', False))
            freeze = _finite(c.get('freezeFrame', 0.0), 0.0, 0.0, 30.0)
            clip_vol = 0.0 if (trk.get('muted') or any_solo_audio) else _finite(c.get('volume', 1.0), 1.0, 0.0, 2.0) * _finite(trk.get('volume', 1.0), 1.0, 0.0, 2.0)
            out_dur = (b - a) / speed + freeze

            # Video filter chain
            vf = []
            crop = c.get('crop')
            if isinstance(crop, dict) and any(float(crop.get(k, 0)) > 0.001 for k in ('left', 'right', 'top', 'bottom')):
                cl = _finite(crop.get('left', 0), 0, 0, 0.45)
                cr = _finite(crop.get('right', 0), 0, 0, 0.45)
                ct = _finite(crop.get('top', 0), 0, 0, 0.45)
                cb = _finite(crop.get('bottom', 0), 0, 0, 0.45)
                cw = max(0.1, 1.0 - cl - cr)
                ch = max(0.1, 1.0 - ct - cb)
                vf.append(f'crop=iw*{cw:.4f}:ih*{ch:.4f}:iw*{cl:.4f}:ih*{ct:.4f}')

            from director_camera import crop_filter
            camera = crop_filter(c,p['preset'],w,h)
            if camera:
                vf.extend(camera)
            elif fit == 'cover':
                vf.append(f'scale={w}:{h}:force_original_aspect_ratio=increase:force_divisible_by=2,crop={w}:{h}:(iw-ow)*{focus:.4f}:(ih-oh)/2,setsar=1')
            else:
                vf.append(f'scale={w}:{h}:force_original_aspect_ratio=decrease:force_divisible_by=2,pad={w}:{h}:(ow-iw)/2:(oh-ih)/2,setsar=1')

            if abs(speed - 1.0) > 1e-4:
                vf.append(f'setpts=(PTS-STARTPTS)/{speed:.5f}')
            if reverse:
                vf.append('reverse')
            if freeze > 0.01:
                vf.append(f'tpad=stop_mode=clone:stop_duration={freeze:.3f}')
            vf.append(f'fps={fps}')

            # Per-clip color grade + project color grade
            vf.extend(_color_grade_filters(c.get('colorGrade')))
            vf.extend(_color_grade_filters(p.get('colorGrade')))

            # Video mask (rectangular dim/spotlight or vignette)
            mask = c.get('mask')
            if isinstance(mask, dict) and mask.get('enabled'):
                mx = int(_finite(mask.get('x', 0.1), 0.1, 0.0, 0.9) * w)
                my = int(_finite(mask.get('y', 0.1), 0.1, 0.0, 0.9) * h)
                mw = max(16, int(_finite(mask.get('width', 0.8), 0.8, 0.05, 1.0) * w))
                mh = max(16, int(_finite(mask.get('height', 0.8), 0.8, 0.05, 1.0) * h))
                if mask.get('shape') == 'circle':
                    vf.append('vignette=angle=1.25')
                else:
                    vf.append(f'drawbox=x=0:y=0:w={w}:h={my}:color=black:t=fill')
                    vf.append(f'drawbox=x=0:y={my+mh}:w={w}:h={max(0,h-my-mh)}:color=black:t=fill')
                    vf.append(f'drawbox=x=0:y={my}:w={mx}:h={mh}:color=black:t=fill')
                    vf.append(f'drawbox=x={mx+mw}:y={my}:w={max(0,w-mx-mw)}:h={mh}:color=black:t=fill')

            # Video fade in/out
            fin = _finite(c.get('fadeIn', 0.0), 0.0, 0.0, out_dur * 0.45)
            fout = _finite(c.get('fadeOut', 0.0), 0.0, 0.0, out_dur * 0.45)
            if fin > 0.02:
                vf.append(f'fade=t=in:st=0:d={fin:.3f}')
            if fout > 0.02:
                vf.append(f'fade=t=out:st={max(0.0, out_dur - fout):.3f}:d={fout:.3f}')

            # Audio filter chain
            # Bound source input before speed/reverse filters: output trim alone leaks out-of-range frames.
            args = ['-ss', f'{a:.4f}', '-t', f'{b-a:.4f}', '-i', str(src)]
            if not has_audio or clip_vol <= 0.0001:
                args += ['-f', 'lavfi', '-i', 'anullsrc=r=48000:cl=stereo']
                af = ['aresample=48000', f'atrim=0:{out_dur:.4f}', 'apad']
                amap = '1:a:0'
            else:
                any_audio = True
                af = []
                af.extend(_atempo_chain(speed))
                if reverse:
                    af.append('areverse')
                af.extend(_audio_dsp_filters(am, p.get('clean_audio', True)))
                if abs(clip_vol - 1.0) > 1e-3:
                    af.append(f'volume={clip_vol:.4f}')
                if fin > 0.02:
                    af.append(f'afade=t=in:st=0:d={fin:.3f}')
                if fout > 0.02:
                    af.append(f'afade=t=out:st={max(0.0, out_dur - fout):.3f}:d={fout:.3f}')
                af.append('aresample=48000:async=1:first_pts=0')
                if freeze > 0.01:af.append('apad')
                amap = '0:a:0'

            clip_file = tmp / f'clip{i:03}.mp4'
            clip_args=args + [
                '-t', f'{out_dur:.4f}',
                '-map', '0:v:0', '-map', amap,
                '-vf', ','.join(vf),
                '-af', ','.join(af),
                '-c:v', 'libx264', '-preset', 'veryfast', '-crf', '19', '-pix_fmt', 'yuv420p',
                '-threads', '2', '-c:a', 'aac', '-ar', '48000', '-ac', '2',
                str(clip_file)
            ]
            key=None;deps=[src]
            for cg in (c.get('colorGrade') or {},p.get('colorGrade') or {}):
                if cg.get('enabled') and cg.get('lutPath'):deps.append(cg['lutPath'])
            if use_cache:
                try:key=fingerprint(deps,clip_args[:-1])
                except (OSError,ValueError):key=None
            if key and copy_cached(key,clip_file,out_dur):
                cache_hits+=1;progress(f'Reusing cached clip {i+1}')
            else:
                ff(clip_args,tmp);cache_misses+=int(use_cache)
                if key:
                    try:
                        if fingerprint(deps,clip_args[:-1])==key:store(key,clip_file)
                    except (OSError,ValueError):pass
            rendered_clips.append(clip_file)
            rendered_durations.append(duration(probe(clip_file)))

        # Join clips (with xfade/acrossfade if transitions exist, otherwise fast concat)
        has_transitions = any(
            i > 0 and isinstance(c.get('transitionIn'), dict) and c['transitionIn'].get('type', 'none') in TRANSITION_TYPES and c['transitionIn'].get('type', 'none') != 'none'
            for i, c in enumerate(clips)
        )
        joined = tmp / 'joined.mp4'
        if len(rendered_clips) == 1:
            shutil.copyfile(rendered_clips[0], joined)
            total = rendered_durations[0]
        elif not has_transitions:
            (tmp / 'concat.txt').write_text(''.join(f"file '{f.name}'\n" for f in rendered_clips), encoding='utf-8')
            ff(['-f', 'concat', '-safe', '1', '-i', 'concat.txt', '-c', 'copy', str(joined)], tmp)
            total = duration(probe(joined))
        else:
            progress('Applying clip transitions')
            targs = []
            for f in rendered_clips:
                targs += ['-i', str(f)]
            v_filters = []
            a_filters = []
            cur_v = '0:v:0'
            cur_a = '0:a:0'
            cur_len = rendered_durations[0]
            for i in range(1, len(rendered_clips)):
                tr = clips[i].get('transitionIn') or {}
                ttype = tr.get('type', 'none')
                if ttype not in TRANSITION_TYPES or ttype == 'none':
                    # Do not insert a synthetic fade at hard-cut boundaries.
                    v_out=f'xv{i}';a_out=f'xa{i}'
                    v_filters.append(f'[{cur_v}][{i}:v:0]concat=n=2:v=1:a=0[{v_out}]')
                    a_filters.append(f'[{cur_a}][{i}:a:0]concat=n=2:v=0:a=1[{a_out}]')
                    cur_v,cur_a=v_out,a_out;cur_len+=rendered_durations[i]
                    continue
                tdur = min(_finite(tr.get('duration', 0.5), 0.5, 0.05, 3.0), cur_len * 0.45, rendered_durations[i] * 0.45)
                offset = max(0.0, cur_len - tdur)
                v_out = f'xv{i}'
                a_out = f'xa{i}'
                v_filters.append(f'[{cur_v}][{i}:v:0]xfade=transition={ttype}:duration={tdur:.3f}:offset={offset:.3f}[{v_out}]')
                a_filters.append(f'[{cur_a}][{i}:a:0]acrossfade=d={tdur:.3f}:c1=tri:c2=tri[{a_out}]')
                cur_v, cur_a = v_out, a_out
                cur_len = offset + rendered_durations[i]
            ff(targs + [
                '-filter_complex', ';'.join(v_filters + a_filters),
                '-map', f'[{cur_v}]', '-map', f'[{cur_a}]',
                '-c:v', 'libx264', '-preset', 'veryfast', '-crf', '19', '-pix_fmt', 'yuv420p',
                '-c:a', 'aac', '-ar', '48000', '-ac', '2', str(joined)
            ], tmp)
            total = duration(probe(joined))

        # Composite timed layers (visual, character, motion, text, adjustment, audio)
        progress('Compositing multi-track layers, titles & audio mix')
        active_layers = []
        text_layers = []
        for l in p.get('layers', []):
            trk = _track_state(p, l.get('trackId', ''))
            if not l.get('visible', True) or not trk.get('visible', True):
                continue
            kind = l.get('kind', 'overlay')
            if kind == 'text':
                if str(l.get('text', '')).strip():
                    text_layers.append(l)
                continue
            if kind == 'audio':
                if l.get('muted') or trk.get('muted'):
                    continue
                if any_solo_audio and not trk.get('solo'):
                    continue
            if kind in ('overlay', 'image', 'motion', 'character', 'audio') and l.get('path'):
                active_layers.append(l)

        gpu_indices={}
        comp_args = ['-i', str(joined)]
        if p.get('gpuCompositingEnabled') is True:
            from gpu_compositor import static_geometry,capability,device_args
            # One GPU overlay per render avoids many uploads/downloads on low-memory hardware.
            for i,l in enumerate(active_layers):
                geometry=static_geometry(l,w,h,total)
                if geometry:
                    gpu_indices[i]=geometry;break
            gpu_report={'status':'unsupported-layer' if not gpu_indices else 'unavailable','layers':0}
            if gpu_indices:
                if capability()['available']:
                    comp_args=device_args()+comp_args;gpu_report={'status':'opencl','layers':1}
                    progress('Using OpenCL GPU for one static visual layer; other filters run on CPU')
                else:
                    gpu_indices={};progress('OpenCL probe failed; using CPU compositor')
            else:progress('No supported static full-duration layer; using CPU compositor')
        fc = []
        cur_v = '0:v:0'
        audio_inputs = ['0:a:0']
        effects_inputs = []
        in_idx = 1

        for layer_index,l in enumerate(active_layers):
            lp = Path(l['path']).resolve(strict=True)
            kind = l['kind']
            start = _finite(l.get('start', 0.0), 0.0, 0.0, max(0.0, total - 0.1))
            length = _finite(l.get('duration', 2.0), 2.0, 0.1, max(0.1, total - start))
            if kind in ('overlay', 'image', 'motion', 'character'):
                is_img = lp.suffix.lower() in ('.png', '.jpg', '.jpeg', '.webp', '.bmp')
                if is_img:
                    comp_args += ['-loop', '1', '-framerate', str(fps), '-t', f'{length:.4f}', '-i', str(lp)]
                else:
                    comp_args += ['-i', str(lp)]
                width = max(2, int(w * _finite(l.get('width', 0.35), 0.35, 0.05, 1.0)) // 2 * 2)
                opacity = _finite(l.get('opacity', 1.0), 1.0, 0.05, 1.0)
                rot_deg = _finite(l.get('rotation', 0.0), 0.0, -360.0, 360.0)
                if layer_index in gpu_indices:
                    from gpu_compositor import graph
                    ow,ox,oy=gpu_indices[layer_index]
                    fc.extend(graph(cur_v,f'{in_idx}:v:0',f'v{in_idx}',ow,ox,oy))
                    cur_v=f'v{in_idx}';in_idx+=1;continue
                chain = [f'[{in_idx}:v:0]trim=duration={length:.4f}', f'setpts=PTS-STARTPTS+{start:.4f}/TB', f'scale={width}:-2', 'format=rgba']
                ck = l.get('chromaKey')
                if isinstance(ck, dict) and ck.get('enabled'):
                    ck_col = re.sub(r'[^0-9A-Fa-f]', '', str(ck.get('color', '00FF00')))[:6] or '00FF00'
                    sim = _finite(ck.get('similarity', 0.25), 0.25, 0.01, 0.8)
                    bld = _finite(ck.get('blend', 0.1), 0.1, 0.0, 0.5)
                    chain.append(f'chromakey=0x{ck_col}:{sim:.3f}:{bld:.3f}')
                if opacity < 0.999:
                    chain.append(f'colorchannelmixer=aa={opacity:.3f}')
                if abs(rot_deg) > 0.5:
                    rad = rot_deg * math.pi / 180.0
                    chain.append(f'rotate={rad:.4f}:c=none:ow=rotw({rad:.4f}):oh=roth({rad:.4f})')
                fc.append(','.join(chain) + f'[ov{in_idx}]')

                # Position animation (keyframes or start->end linear)
                x0 = int(w * _finite(l.get('x', 0.05), 0.05, 0.0, 0.95))
                y0 = int(h * _finite(l.get('y', 0.05), 0.05, 0.0, 0.95))
                x1 = int(w * _finite(l.get('end_x', l.get('x', 0.05)), 0.05, 0.0, 0.95))
                y1 = int(h * _finite(l.get('end_y', l.get('y', 0.05)), 0.05, 0.0, 0.95))
                kfs = l.get('keyframes', [])
                kx = [k for k in kfs if k.get('property') == 'x']
                ky = [k for k in kfs if k.get('property') == 'y']
                if len(kx) >= 2:
                    kx.sort(key=lambda k: float(k['time']))
                    x0 = int(w * _finite(kx[0]['value'], 0.05, 0.0, 0.95))
                    x1 = int(w * _finite(kx[-1]['value'], 0.05, 0.0, 0.95))
                if len(ky) >= 2:
                    ky.sort(key=lambda k: float(k['time']))
                    y0 = int(h * _finite(ky[0]['value'], 0.05, 0.0, 0.95))
                    y1 = int(h * _finite(ky[-1]['value'], 0.05, 0.0, 0.95))
                ex = f'{x0}+({x1-x0})*(t-{start:.4f})/{length:.4f}' if x1 != x0 else str(x0)
                ey = f'{y0}+({y1-y0})*(t-{start:.4f})/{length:.4f}' if y1 != y0 else str(y0)
                # Preserve every linear position keyframe, rather than only endpoints.
                def linear_curve(points,scale,fallback):
                    if not points or len(points)>81 or any(k.get('easing','linear')!='linear' for k in points):return fallback
                    pairs=sorted((_finite(k.get('time'),0,0,length),scale*_finite(k.get('value'),0,0,.95)) for k in points)
                    if any(b[0]<=a[0] for a,b in zip(pairs,pairs[1:])):return fallback
                    expr=f'{pairs[-1][1]:.4f}'
                    for (ta,va),(tb,vb) in reversed(list(zip(pairs,pairs[1:]))):
                        expr=f'if(lt(t\\,{start+tb:.4f})\\,{va:.4f}+({vb-va:.4f})*clip((t-{start+ta:.4f})/{tb-ta:.4f}\\,0\\,1)\\,{expr})'
                    return expr
                ex=linear_curve(kx,w,ex);ey=linear_curve(ky,h,ey)
                fc.append(f'[{cur_v}][ov{in_idx}]overlay=x={ex}:y={ey}:eval=frame:eof_action=pass:repeatlast=0:enable=between(t\\,{start:.4f}\\,{start+length:.4f})[v{in_idx}]')
                cur_v = f'v{in_idx}'
                in_idx += 1
            elif kind == 'audio':
                any_audio = True
                comp_args += ['-i', str(lp)]
                delay = round(start * 1000)
                trk = _track_state(p, l.get('trackId', ''))
                vol = _finite(l.get('volume', 0.8), 0.8, 0.0, 2.0) * _finite(trk.get('volume',1.0),1.0,0.0,2.0)
                afin = _finite(l.get('fadeIn', 0.0), 0.0, 0.0, length * 0.45)
                afout = _finite(l.get('fadeOut', 0.0), 0.0, 0.0, length * 0.45)
                achain = [f'[{in_idx}:a:0]atrim=duration={length:.4f}', 'asetpts=PTS-STARTPTS', 'aresample=48000', 'aformat=channel_layouts=stereo', f'volume={vol:.4f}']
                if afin > 0.02:
                    achain.append(f'afade=t=in:st=0:d={afin:.3f}')
                if afout > 0.02:
                    achain.append(f'afade=t=out:st={max(0.0, length - afout):.3f}:d={afout:.3f}')
                achain.append(f'adelay={delay}:all=1')
                fc.append(','.join(achain) + f'[a{in_idx}]')
                (effects_inputs if l.get('trackId')=='trk-ai-sfx' else audio_inputs).append(f'a{in_idx}')
                in_idx += 1

        # Add music bed with optional sidechain ducking
        music_idx = None
        if music and gain > 0.001:
            any_audio = True
            comp_args += ['-stream_loop', '-1', '-i', str(music)]
            music_idx = in_idx
            in_idx += 1

        # Burn in title, text layers, and SRT captions on cur_v
        post_vf = []
        if p.get('title'):
            from engine import ass_title
            (tmp / 'title.ass').write_text(ass_title(p['title'], w, h), encoding='utf-8')
            post_vf.append('ass=title.ass')
        if text_layers:
            (tmp / 'text_layers.ass').write_text(_build_text_layers_ass(text_layers, w, h), encoding='utf-8')
            post_vf.append('ass=text_layers.ass')
        if subs:
            if subs.suffix.lower() != '.srt':
                raise ValueError('Subtitles must be UTF-8 SRT')
            shutil.copyfile(subs, tmp / 'captions.srt')
            post_vf.append("subtitles=captions.srt:force_style='Alignment=2,FontSize=24,Outline=2,Shadow=1,MarginV=28'")

        if post_vf:
            fc.append(f'[{cur_v}]' + ','.join(post_vf) + '[vfinal]')
            cur_v = 'vfinal'

        # Audio mix + optional ducking + loudness normalization
        if len(audio_inputs) > 1:
            fc.append(''.join(f'[{x}]' for x in audio_inputs) + f'amix=inputs={len(audio_inputs)}:duration=first:normalize=0[amix_main]')
            voice_bus = 'amix_main'
        else:
            voice_bus = audio_inputs[0]

        if music_idx is not None:
            fc.append(f'[{music_idx}:a:0]atrim=duration={total:.4f},asetpts=PTS-STARTPTS,aresample=48000,aformat=channel_layouts=stereo,volume={gain:.4f}[mbed]')
            if am.get('ducking'):
                ratio = max(2.0, min(10.0, 2.0 + _finite(am.get('duckingDepth', 0.45), 0.45, 0.1, 0.9) * 8.0))
                fc.append(f'[{voice_bus}]asplit=2[vmain][vsc];[mbed][vsc]sidechaincompress=threshold=0.04:ratio={ratio:.2f}:attack=25:release=350[mduck];[vmain][mduck]amix=inputs=2:duration=first:normalize=0,alimiter=limit=0.95[afinal]')
            else:
                fc.append(f'[{voice_bus}][mbed]amix=inputs=2:duration=first:normalize=0,alimiter=limit=0.95[afinal]')
            final_a = 'afinal'
        else:
            final_a = voice_bus

        # Mix generated SFX after music ducking so they do not drive the speech detector.
        if effects_inputs:
            fc.append(''.join(f'[{x}]' for x in [final_a,*effects_inputs]) + f'amix=inputs={1+len(effects_inputs)}:duration=first:normalize=0,alimiter=limit=0.95[a_with_sfx]')
            final_a='a_with_sfx'

        # Video encoder options
        enc_opts = {
            'libx264': ['-c:v', 'libx264', '-preset', 'veryfast', '-crf', '18', '-pix_fmt', 'yuv420p'],
            'h264_qsv': ['-c:v', 'h264_qsv', '-global_quality', '20', '-pix_fmt', 'nv12'],
            'h264_nvenc': ['-c:v', 'h264_nvenc', '-preset', 'p5', '-cq', '19', '-b:v', '0', '-pix_fmt', 'nv12'],
            'h264_amf': ['-c:v', 'h264_amf', '-quality', 'quality', '-rc', 'cqp', '-qp_i', '19', '-qp_p', '21', '-pix_fmt', 'nv12'],
        }[encoder]

        pre_master = tmp / 'pre_master.mp4'
        if fc:
            v_map = f'[{cur_v}]' if cur_v != '0:v:0' else '0:v:0'
            a_map = f'[{final_a}]' if final_a != '0:a:0' else '0:a:0'
            ff(comp_args + [
                '-filter_complex', ';'.join(fc),
                '-map', v_map, '-map', a_map,
                '-t', f'{total:.4f}',
                *enc_opts, '-c:a', 'aac', '-ar', '48000', '-b:a', '192k',
                '-movflags', '+faststart', str(pre_master)
            ], tmp)
        else:
            if encoder == 'libx264':
                shutil.copyfile(joined, pre_master)
            else:
                ff(['-i', str(joined), '-map', '0:v:0', '-map', '0:a:0', *enc_opts, '-c:a', 'copy', '-movflags', '+faststart', str(pre_master)], tmp)

        final_tmp = tmp / 'final.mp4'
        if any_audio and measurable_loudness(['-i', str(pre_master)], cwd=tmp):
            progress(f'Mastering loudness to {target_lufs:.1f} LUFS / {target_tp:.1f} dBTP')
            ff(['-i', str(pre_master), '-map', '0:v:0', '-map', '0:a:0', '-c:v', 'copy', '-af', loudnorm_filter, '-c:a', 'aac', '-ar', '48000', '-b:a', '192k', '-movflags', '+faststart', str(final_tmp)], tmp)
        else:
            shutil.copyfile(pre_master, final_tmp)

        report = finalize(final_tmp, out)
        return {
            **report,
            'schemaVersion': SCHEMA_VERSION,
            'width': w,
            'height': h,
            'fps': fps,
            'encoder': encoder,
            'targetLufs': target_lufs,
            'targetTruePeak': target_tp,
            'cacheHits':cache_hits,'cacheMisses':cache_misses,'gpuCompositor':gpu_report,
        }


def extract_waveform(path, bins=180):
    """Extract normalized real audio peak waveform array via FFmpeg PCM decode."""
    p = Path(path).resolve(strict=True)
    bins = max(20, min(1000, int(bins)))
    info = probe(p)
    if not any(s['codec_type'] == 'audio' for s in info['streams']):
        return {'has_audio': False, 'peaks': [0.0] * bins, 'duration': duration(info)}
    with tempfile.TemporaryDirectory(prefix='wave-') as tmp:
        wav = Path(tmp) / 'mono.wav'
        ff(['-i', str(p), '-vn', '-ac', '1', '-ar', '8000', '-c:a', 'pcm_s16le', str(wav)])
        with wave.open(str(wav), 'rb') as wf:
            raw = wf.readframes(wf.getnframes())
    n = len(raw) // 2
    if n == 0:
        return {'has_audio': True, 'peaks': [0.0] * bins, 'duration': duration(info)}
    samples = struct.unpack(f'<{n}h', raw)
    step = max(1, n // bins)
    peaks = []
    for i in range(bins):
        lo = i * step
        hi = min(n, lo + step)
        if lo >= n:
            peaks.append(0.0)
            continue
        chunk = samples[lo:hi]
        peak = max(abs(x) for x in chunk) / 32768.0
        peaks.append(round(peak, 4))
    return {'has_audio': True, 'peaks': peaks, 'duration': duration(info)}


def extract_thumbnails(path, count=6, width=144):
    """Extract real base64 JPEG clip thumbnail frames evenly across media duration."""
    p = Path(path).resolve(strict=True)
    info = video_info(p)
    d = duration(info)
    count = max(1, min(16, int(count)))
    width = max(64, min(320, int(width)))
    thumbs = []
    for i in range(count):
        t = d * (i + 0.5) / count
        proc = subprocess.run(
            [tool('ffmpeg'), '-v', 'error', '-ss', f'{t:.3f}', '-i', str(p), '-frames:v', '1', '-vf', f'scale={width}:-2', '-q:v', '6', '-f', 'image2pipe', '-vcodec', 'mjpeg', '-'],
            capture_output=True, timeout=20
        )
        if proc.returncode == 0 and proc.stdout:
            thumbs.append({'time': round(t, 2), 'dataUrl': 'data:image/jpeg;base64,' + base64.b64encode(proc.stdout).decode('ascii')})
    return {'path': str(p), 'duration': d, 'thumbnails': thumbs}


def generate_proxy(source, output, height=360, encoder='libx264', progress=lambda s: None):
    """Generate a fast lightweight editing proxy without touching original footage."""
    src = Path(source).resolve(strict=True)
    out = new_output(output)
    height = max(240, min(720, int(height)))
    video_info(src)
    progress(f'Generating {height}p editing proxy for {src.name}')
    enc = encoder if encoder in ('libx264', 'h264_qsv', 'h264_nvenc', 'h264_amf') else 'libx264'
    with tempfile.TemporaryDirectory(dir=out.parent, prefix='proxy-') as tmp:
        temp = Path(tmp) / 'proxy.mp4'
        enc_args = ['-c:v', 'libx264', '-preset', 'ultrafast', '-crf', '26', '-pix_fmt', 'yuv420p'] if enc == 'libx264' else ['-c:v', enc, '-pix_fmt', 'nv12']
        ff(['-i', str(src), '-map', '0:v:0', '-map', '0:a?', '-vf', f'scale=-2:{height}:force_divisible_by=2', *enc_args, '-c:a', 'aac', '-b:a', '96k', '-movflags', '+faststart', str(temp)])
        return {**finalize(temp, out), 'source': str(src), 'height': height}


def export_otio(project, output):
    """Export Universal Timeline v2 to OpenTimelineIO (.otio) JSON with full Manarah metadata."""
    p = migrate_to_v2(project)
    out = Path(output).resolve()
    if out.suffix.lower() != '.otio' or out.exists():
        raise ValueError('Choose a new .otio output filename')
    out.parent.mkdir(parents=True, exist_ok=True)
    fps = float(p.get('fps', 30))

    def rt(sec):
        return {'OTIO_SCHEMA': 'RationalTime.1', 'rate': fps, 'value': round(float(sec) * fps, 4)}

    def tr(start_s, dur_s):
        return {'OTIO_SCHEMA': 'TimeRange.1', 'start_time': rt(start_s), 'duration': rt(dur_s)}

    v_children = []
    for c in p['clips']:
        dur = max(0.15, float(c['end']) - float(c['start']))
        tr_in = c.get('transitionIn')
        if isinstance(tr_in, dict) and tr_in.get('type', 'none') != 'none':
            td = _finite(tr_in.get('duration', 0.5), 0.5, 0.05, 3.0)
            v_children.append({
                'OTIO_SCHEMA': 'Transition.1',
                'name': tr_in.get('type', 'dissolve'),
                'transition_type': 'SMPTE_Dissolve',
                'in_offset': rt(td / 2),
                'out_offset': rt(td / 2),
                'metadata': {'manarah': tr_in},
            })
        v_children.append({
            'OTIO_SCHEMA': 'Clip.2',
            'name': c.get('label') or Path(c['path']).name,
            'source_range': tr(c['start'], dur),
            'media_reference': {
                'OTIO_SCHEMA': 'ExternalReference.1',
                'target_url': Path(c['path']).resolve().as_uri(),
                'available_range': tr(0, c['end']),
            },
            'metadata': {'manarah': c},
        })

    audio_children = []
    overlay_children = []
    for l in p.get('layers', []):
        item = {
            'OTIO_SCHEMA': 'Clip.2',
            'name': l.get('label') or (Path(l['path']).name if l.get('path') else l.get('text', 'Layer')[:32]),
            'source_range': tr(0, l.get('duration', 2.0)),
            'media_reference': (
                {'OTIO_SCHEMA': 'ExternalReference.1', 'target_url': Path(l['path']).resolve().as_uri()}
                if l.get('path') else {'OTIO_SCHEMA': 'MissingReference.1'}
            ),
            'metadata': {'manarah': l},
        }
        if l.get('kind') == 'audio':
            audio_children.append(item)
        else:
            overlay_children.append(item)

    tracks = [
        {'OTIO_SCHEMA': 'Track.1', 'name': 'Video 1', 'kind': 'Video', 'children': v_children, 'metadata': {}},
    ]
    if overlay_children:
        tracks.append({'OTIO_SCHEMA': 'Track.1', 'name': 'Overlays & Motion', 'kind': 'Video', 'children': overlay_children, 'metadata': {}})
    if audio_children:
        tracks.append({'OTIO_SCHEMA': 'Track.1', 'name': 'Audio Layers', 'kind': 'Audio', 'children': audio_children, 'metadata': {}})

    doc = {
        'OTIO_SCHEMA': 'Timeline.1',
        'name': str(p.get('name', 'Manarah Timeline')),
        'global_start_time': rt(0),
        'tracks': {
            'OTIO_SCHEMA': 'Stack.1',
            'name': 'tracks',
            'children': tracks,
            'metadata': {},
        },
        'metadata': {
            'manarah': {
                'schemaVersion': SCHEMA_VERSION,
                'project': p,
            }
        },
    }
    with out.open('x', encoding='utf-8') as f:
        json.dump(doc, f, ensure_ascii=False, indent=2)
    return {'output': str(out), 'format': 'OpenTimelineIO.1', 'clipCount': len(p['clips']), 'layerCount': len(p['layers'])}


def import_otio(source):
    """Import OpenTimelineIO (.otio) file, restoring full Manarah metadata when present."""
    p = Path(source).resolve(strict=True)
    if p.stat().st_size > 10_000_000:
        raise ValueError('OTIO file exceeds 10 MB limit')
    doc = json.loads(p.read_text(encoding='utf-8-sig'))
    if not isinstance(doc, dict) or not str(doc.get('OTIO_SCHEMA', '')).startswith('Timeline.'):
        raise ValueError('Invalid OpenTimelineIO Timeline file')

    # If exported by Manarah, preserve all rich Manarah properties verbatim
    meta_proj = doc.get('metadata', {}).get('manarah', {}).get('project')
    if isinstance(meta_proj, dict) and isinstance(meta_proj.get('clips'), list):
        return {'name': str(doc.get('name', p.stem))[:120], 'project': migrate_to_v2(meta_proj), 'nativeManarah': True}

    # Standard third-party OTIO import
    clips = []
    layers = []
    for track in doc.get('tracks', {}).get('children', []):
        if not isinstance(track, dict):
            continue
        tkind = track.get('kind', 'Video')
        for child in track.get('children', []):
            if not isinstance(child, dict) or not str(child.get('OTIO_SCHEMA', '')).startswith('Clip.'):
                continue
            ref = child.get('media_reference') or {}
            url = str(ref.get('target_url', ''))
            if url.startswith('file:///'):
                from urllib.parse import unquote
                local_path = unquote(url[8:] if os.name == 'nt' else url[7:])
            elif url.startswith('file://'):
                from urllib.parse import unquote
                local_path = unquote(url[7:])
            else:
                local_path = url
            sr = child.get('source_range') or {}
            st = sr.get('start_time') or {'value': 0, 'rate': 30}
            du = sr.get('duration') or {'value': 30, 'rate': 30}
            start_s = float(st.get('value', 0)) / max(1.0, float(st.get('rate', 30)))
            dur_s = float(du.get('value', 30)) / max(1.0, float(du.get('rate', 30)))
            if not local_path or dur_s < 0.15:
                continue
            if tkind == 'Video' and not clips or (tkind == 'Video' and track.get('name') == 'Video 1'):
                clips.append({'path': local_path, 'start': round(start_s, 3), 'end': round(start_s + dur_s, 3), 'label': child.get('name', '')})
            elif tkind == 'Audio':
                layers.append({'kind': 'audio', 'path': local_path, 'start': 0.0, 'duration': round(dur_s, 3), 'volume': 0.8})
    return {
        'name': str(doc.get('name', p.stem))[:120],
        'project': migrate_to_v2({'clips': clips, 'layers': layers}),
        'nativeManarah': False,
    }
