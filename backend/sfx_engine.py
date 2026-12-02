"""Studio-Grade Procedural DSP Sound Effects Library & Auto Sound Design Engine.
Generates 12 clean 48kHz stereo WAV SFX + modern Reels musical beds with zero copyright risk,
and supports automatic event-synced sound design + user custom SFX packs."""
import math
import os
import random
import struct
import tempfile
import wave
from pathlib import Path
from engine import ff, probe, duration
from production import new_output, finalize

SR = 48000

SFX_CATALOG = [
    {'id': 'whoosh_fast', 'name': 'Fast Air Whoosh', 'nameAr': 'هواء انتقال سريع', 'category': 'Transitions', 'duration': 0.42},
    {'id': 'whoosh_deep', 'name': 'Deep Zoom Swoosh', 'nameAr': 'سوش زوم عميق', 'category': 'Transitions', 'duration': 0.58},
    {'id': 'pop_bubble', 'name': 'Crisp Reels Pop', 'nameAr': 'بوب ظهور عنصر', 'category': 'UI & Text', 'duration': 0.16},
    {'id': 'pop_soft', 'name': 'Soft UI Click', 'nameAr': 'نقرة خفيفة', 'category': 'UI & Text', 'duration': 0.11},
    {'id': 'riser_cinematic', 'name': 'Cinematic Tension Riser', 'nameAr': 'تصاعد تشويقي للهوك', 'category': 'Hooks & Reveals', 'duration': 1.35},
    {'id': 'impact_boom', 'name': 'Sub-Bass Impact Hit', 'nameAr': 'ضربة بيس سينمائية', 'category': 'Hooks & Reveals', 'duration': 0.95},
    {'id': 'glitch_digital', 'name': 'RGB Digital Glitch', 'nameAr': 'تشويش رقمي جليتش', 'category': 'FX', 'duration': 0.28},
    {'id': 'shutter_flash', 'name': 'Camera Flash Shutter', 'nameAr': 'فلاش كاميرا', 'category': 'Transitions', 'duration': 0.22},
    {'id': 'ding_highlight', 'name': 'Warm Tip Chime', 'nameAr': 'رنين نصيحة ذهبية', 'category': 'Educational', 'duration': 0.85},
    {'id': 'typing_click', 'name': 'Mechanical Keystroke', 'nameAr': 'نقرة كيبورد', 'category': 'UI & Text', 'duration': 0.08},
    {'id': 'ambient_edu_pad', 'name': 'Warm Educational Pad Bed', 'nameAr': 'خلفية تعليمية هادئة', 'category': 'Music Beds', 'duration': 8.0},
    {'id': 'ambient_reels_beat', 'name': 'Modern Minimal Reels Beat', 'nameAr': 'إيقاع ريلز عصري هادئ', 'category': 'Music Beds', 'duration': 8.0},
]


def assets_root():
    env = os.environ.get('MANARAH_ASSETS')
    if env and Path(env).is_dir():
        return Path(env)
    candidates = [
        Path(__file__).resolve().parent.parent / 'assets',
        Path(__file__).resolve().parent / 'assets',
    ]
    for c in candidates:
        if c.is_dir():
            return c
    d = Path(__file__).resolve().parent.parent / 'assets'
    d.mkdir(parents=True, exist_ok=True)
    return d


def sfx_dir():
    d = assets_root() / 'sfx'
    d.mkdir(parents=True, exist_ok=True)
    return d


def fonts_dir():
    d = assets_root() / 'fonts'
    d.mkdir(parents=True, exist_ok=True)
    return d


def _write_stereo_wav(path, left, right):
    n = min(len(left), len(right))
    peak = max([1e-6] + [abs(x) for x in left[:n]] + [abs(x) for x in right[:n]])
    scale = min(1.0, 0.92 / peak)
    buf = bytearray(n * 4)
    for i in range(n):
        lv = max(-32767, min(32767, int(left[i] * scale * 32767)))
        rv = max(-32767, min(32767, int(right[i] * scale * 32767)))
        struct.pack_into('<hh', buf, i * 4, lv, rv)
    with wave.open(str(path), 'wb') as wf:
        wf.setnchannels(2)
        wf.setsampwidth(2)
        wf.setframerate(SR)
        wf.writeframes(bytes(buf))


def _biquad_bandpass(samples, freq_fn, q=2.2):
    """Time-varying resonant bandpass filter for silky cinematic air whooshes & risers."""
    out = [0.0] * len(samples)
    x1 = x2 = y1 = y2 = 0.0
    for i, x0 in enumerate(samples):
        f = max(45.0, min(SR * 0.45, freq_fn(i / SR)))
        w0 = 2.0 * math.pi * f / SR
        alpha = math.sin(w0) / (2.0 * q)
        c = math.cos(w0)
        b0 = alpha
        b1 = 0.0
        b2 = -alpha
        a0 = 1.0 + alpha
        a1 = -2.0 * c
        a2 = 1.0 - alpha
        y0 = (b0 * x0 + b1 * x1 + b2 * x2 - a1 * y1 - a2 * y2) / a0
        x2, x1 = x1, x0
        y2, y1 = y1, y0
        out[i] = y0
    return out


def _synth_whoosh(dur, f_lo, f_hi, pan_dir=1.0, seed=11):
    rng = random.Random(seed)
    n = int(SR * dur)
    noise = [rng.uniform(-1.0, 1.0) for _ in range(n)]
    # Smooth bell envelope peaking at 45% of duration
    bp = _biquad_bandpass(noise, lambda t: f_lo + (f_hi - f_lo) * math.sin(math.pi * min(1.0, t / dur)) ** 1.3, q=1.8)
    left, right = [], []
    for i in range(n):
        p = i / n
        env = math.sin(math.pi * p) ** 1.6
        sub = 0.25 * math.sin(2 * math.pi * (95 + 140 * (1 - p)) * (i / SR)) * env
        val = bp[i] * env * 1.8 + sub
        pan = 0.5 + 0.38 * pan_dir * (2 * p - 1)
        left.append(val * math.sqrt(max(0.0, 1.0 - pan)))
        right.append(val * math.sqrt(max(0.0, pan)))
    return left, right


def _synth_pop(dur=0.16, f0=220.0, f1=720.0):
    n = int(SR * dur)
    left, right = [], []
    phase = 0.0
    for i in range(n):
        t = i / SR
        p = t / dur
        freq = f0 + (f1 - f0) * math.exp(-p * 9.0) + 180 * math.sin(math.pi * p)
        phase += 2 * math.pi * freq / SR
        env = (1.0 - math.exp(-t * 360.0)) * math.exp(-p * 6.5)
        body = math.sin(phase) + 0.25 * math.sin(phase * 2.0)
        val = body * env
        left.append(val)
        right.append(val * 0.96)
    return left, right


def _synth_riser(dur=1.35):
    rng = random.Random(42)
    n = int(SR * dur)
    noise = [rng.uniform(-1.0, 1.0) for _ in range(n)]
    bp = _biquad_bandpass(noise, lambda t: 180.0 * (22.0 ** (t / dur)), q=3.2)
    left, right = [], []
    ph1 = ph2 = 0.0
    for i in range(n):
        t = i / SR
        p = t / dur
        env = (p ** 1.8) * (1.0 - max(0.0, (p - 0.96) / 0.04))
        f = 130.0 * (3.5 ** p)
        ph1 += 2 * math.pi * f / SR
        ph2 += 2 * math.pi * (f * 1.498) / SR
        tone = 0.35 * (math.sin(ph1) + 0.6 * math.sin(ph2))
        val = (bp[i] * 1.7 + tone) * env
        widen = 0.12 * math.sin(2 * math.pi * 4.5 * t)
        left.append(val * (1.0 + widen))
        right.append(val * (1.0 - widen))
    return left, right


def _synth_impact(dur=0.95):
    rng = random.Random(7)
    n = int(SR * dur)
    left, right = [], []
    ph = 0.0
    for i in range(n):
        t = i / SR
        freq = 36.0 + 135.0 * math.exp(-t * 14.0)
        ph += 2 * math.pi * freq / SR
        sub = math.tanh(1.8 * math.sin(ph)) * math.exp(-t * 3.8)
        punch = rng.uniform(-1.0, 1.0) * math.exp(-t * 48.0) * 0.55
        val = (sub * 0.9 + punch) * (1.0 - math.exp(-t * 500.0))
        left.append(val)
        right.append(val)
    return left, right


def _synth_glitch(dur=0.28):
    rng = random.Random(99)
    n = int(SR * dur)
    left, right = [], []
    hold_l = hold_r = 0.0
    for i in range(n):
        t = i / SR
        step = 18 + (i // 1100) * 14
        if i % step == 0:
            gate = 1.0 if ((i // 950) % 3 != 1) else 0.15
            hold_l = rng.uniform(-1.0, 1.0) * gate
            hold_r = rng.uniform(-1.0, 1.0) * gate
        env = math.sin(math.pi * (i / n)) ** 0.5
        buzz = 0.3 * math.sin(2 * math.pi * (820 + (i // 700) * 290) * t)
        left.append((hold_l * 0.75 + buzz) * env)
        right.append((hold_r * 0.75 - buzz) * env)
    return left, right


def _synth_shutter(dur=0.22):
    rng = random.Random(19)
    n = int(SR * dur)
    raw = [rng.uniform(-1.0, 1.0) for _ in range(n)]
    hi = _biquad_bandpass(raw, lambda t: 2800.0 if t < 0.05 else 1900.0, q=1.4)
    left, right = [], []
    for i in range(n):
        t = i / SR
        c1 = math.exp(-t * 95.0)
        c2 = math.exp(-abs(t - 0.055) * 120.0) * (1.0 if t >= 0.045 else 0.0)
        val = hi[i] * (c1 + 0.75 * c2) * 2.2
        left.append(val)
        right.append(val * 0.95)
    return left, right


def _synth_ding(dur=0.85):
    n = int(SR * dur)
    left, right = [], []
    # Warm C6 + G6 + E7 harmonic chime
    partials = [(1046.5, 1.0, 4.2), (1567.98, 0.55, 5.5), (2637.02, 0.25, 7.5)]
    for i in range(n):
        t = i / SR
        atk = 1.0 - math.exp(-t * 280.0)
        v = sum(amp * math.sin(2 * math.pi * f * t) * math.exp(-t * dec) for f, amp, dec in partials) * atk
        left.append(v * (0.95 + 0.05 * math.sin(t * 6)))
        right.append(v * (0.95 - 0.05 * math.sin(t * 6)))
    return left, right


def _synth_typing(dur=0.08):
    rng = random.Random(31)
    n = int(SR * dur)
    left, right = [], []
    for i in range(n):
        t = i / SR
        val = (rng.uniform(-1.0, 1.0) * 0.6 + math.sin(2 * math.pi * 1650 * t) * 0.4) * math.exp(-t * 140.0)
        left.append(val)
        right.append(val)
    return left, right


def _synth_edu_pad(dur=8.0):
    """Warm loopable educational ambient pad (Cmaj9 -> Am9) with soft fade boundaries."""
    n = int(SR * dur)
    left, right = [0.0] * n, [0.0] * n
    chords = [
        [130.81, 196.00, 246.94, 293.66, 329.63],  # Cmaj9
        [110.00, 164.81, 220.00, 246.94, 329.63],  # Am9
    ]
    for i in range(n):
        t = i / SR
        ci = 0 if t < dur / 2.0 else 1
        local = t % (dur / 2.0)
        chord_env = math.sin(math.pi * (local / (dur / 2.0))) ** 0.35
        l_val = r_val = 0.0
        for idx, f in enumerate(chords[ci]):
            l_val += math.sin(2 * math.pi * f * t) * (0.24 / (1 + idx * 0.2))
            r_val += math.sin(2 * math.pi * (f * 1.003) * t + idx * 0.4) * (0.24 / (1 + idx * 0.2))
        loop_env = min(1.0, t / 0.18, (dur - t) / 0.18)
        left[i] = l_val * chord_env * loop_env * 0.45
        right[i] = r_val * chord_env * loop_env * 0.45
    return left, right


def _synth_reels_beat(dur=8.0):
    """Modern minimal electronic Reels pulse bed (120 BPM clean kick + warm sub + soft hi-hat)."""
    rng = random.Random(108)
    n = int(SR * dur)
    left, right = [0.0] * n, [0.0] * n
    beat_sec = 0.5  # 120 BPM
    bass_notes = [65.41, 65.41, 73.42, 82.41]  # C2, C2, D2, E2
    for i in range(n):
        t = i / SR
        b_idx = int(t / beat_sec)
        bt = t - b_idx * beat_sec
        # Soft deep kick on every beat
        kf = 48.0 + 90.0 * math.exp(-bt * 28.0)
        kick = math.sin(2 * math.pi * kf * bt) * math.exp(-bt * 12.0) * 0.45
        # Soft offbeat hat
        ht = (t + beat_sec * 0.5) % beat_sec
        hat = rng.uniform(-1.0, 1.0) * math.exp(-ht * 95.0) * 0.08
        # Warm sidechained bass pulse
        bf = bass_notes[(b_idx // 4) % len(bass_notes)]
        sc = min(1.0, bt / 0.12)
        bass = math.sin(2 * math.pi * bf * t) * sc * 0.28
        # Airy pluck on beat 2 & 4
        pluck = 0.0
        if b_idx % 2 == 1:
            pluck = math.sin(2 * math.pi * (bf * 6.0) * t) * math.exp(-bt * 9.0) * 0.14
        loop_env = min(1.0, t / 0.06, (dur - t) / 0.06)
        left[i] = (kick + bass + hat * 0.8 + pluck * 1.1) * loop_env
        right[i] = (kick + bass + hat * 1.2 + pluck * 0.9) * loop_env
    return left, right


def ensure_sfx_library():
    """Generate all 12 studio WAV SFX assets into assets/sfx/ if not already present."""
    d = sfx_dir()
    generators = {
        'whoosh_fast': lambda: _synth_whoosh(0.42, 180, 2600, 1.0, 11),
        'whoosh_deep': lambda: _synth_whoosh(0.58, 90, 1400, -1.0, 22),
        'pop_bubble': lambda: _synth_pop(0.16, 220, 740),
        'pop_soft': lambda: _synth_pop(0.11, 340, 920),
        'riser_cinematic': lambda: _synth_riser(1.35),
        'impact_boom': lambda: _synth_impact(0.95),
        'glitch_digital': lambda: _synth_glitch(0.28),
        'shutter_flash': lambda: _synth_shutter(0.22),
        'ding_highlight': lambda: _synth_ding(0.85),
        'typing_click': lambda: _synth_typing(0.08),
        'ambient_edu_pad': lambda: _synth_edu_pad(8.0),
        'ambient_reels_beat': lambda: _synth_reels_beat(8.0),
    }
    rows = []
    for item in SFX_CATALOG:
        path = d / f"{item['id']}.wav"
        if not path.is_file() or path.stat().st_size < 1000:
            l, r = generators[item['id']]()
            _write_stereo_wav(path, l, r)
        rows.append({**item, 'path': str(path)})
    return rows


def get_sfx_path(sfx_id, custom_folder=None):
    if custom_folder:
        cf = Path(custom_folder)
        if cf.is_dir():
            for ext in ('.wav', '.mp3', '.m4a', '.ogg'):
                cand = cf / f'{sfx_id}{ext}'
                if cand.is_file():
                    return str(cand)
    ensure_sfx_library()
    p = sfx_dir() / f'{sfx_id}.wav'
    if not p.is_file():
        raise ValueError(f'Unknown SFX: {sfx_id}')
    return str(p)


def apply_auto_sound_design(video_path, events, output, music_bed='ambient_reels_beat', music_volume=0.14, custom_sfx_dir=None, progress=lambda s: None):
    """Mix studio SFX cues at exact millisecond timestamps + optional ducked musical bed onto a video."""
    src = Path(video_path).resolve(strict=True)
    out = new_output(output)
    info = probe(src)
    total = duration(info)
    has_audio = any(s['codec_type'] == 'audio' for s in info['streams'])
    ensure_sfx_library()

    valid_events = []
    for ev in (events or [])[:48]:
        if not isinstance(ev, dict):
            continue
        sfx_id = str(ev.get('sfx', 'whoosh_fast'))
        when = max(0.0, min(max(0.0, total - 0.05), float(ev.get('time', 0.0))))
        vol = max(0.05, min(1.5, float(ev.get('volume', 0.55))))
        valid_events.append((get_sfx_path(sfx_id, custom_sfx_dir), when, vol))

    with tempfile.TemporaryDirectory(dir=out.parent, prefix='autosfx-') as tmp:
        root = Path(tmp)
        args = ['-i', str(src)]
        fc = []
        mix_tags = []
        idx = 1

        if has_audio:
            mix_tags.append('0:a:0')
        else:
            args += ['-f', 'lavfi', '-t', f'{total:.3f}', '-i', 'anullsrc=r=48000:cl=stereo']
            mix_tags.append(f'{idx}:a:0')
            idx += 1

        if music_bed and music_bed != 'none' and music_volume > 0.005:
            bed_path = get_sfx_path(music_bed, custom_sfx_dir)
            args += ['-stream_loop', '-1', '-i', bed_path]
            fc.append(f'[{idx}:a:0]atrim=0:{total:.4f},asetpts=PTS-STARTPTS,aresample=48000,aformat=channel_layouts=stereo,volume={float(music_volume):.3f},afade=t=in:st=0:d=0.3,afade=t=out:st={max(0.0,total-0.45):.3f}:d=0.45[bed]')
            mix_tags.append('bed')
            idx += 1

        for sfx_file, when, vol in valid_events:
            args += ['-i', sfx_file]
            delay_ms = max(0, round(when * 1000))
            fc.append(f'[{idx}:a:0]aresample=48000,aformat=channel_layouts=stereo,volume={vol:.3f},adelay={delay_ms}:all=1[sfx{idx}]')
            mix_tags.append(f'sfx{idx}')
            idx += 1

        fc.append(''.join(f'[{t}]' for t in mix_tags) + f'amix=inputs={len(mix_tags)}:duration=first:normalize=0,alimiter=limit=0.95[aout]')
        temp_mp4 = root / 'sfx_mix.mp4'
        progress(f'Applying Auto Sound Design ({len(valid_events)} SFX cues + bed)')
        ff(args + [
            '-filter_complex', ';'.join(fc),
            '-map', '0:v:0', '-map', '[aout]',
            '-t', f'{total:.4f}',
            '-c:v', 'copy',
            '-c:a', 'aac', '-ar', '48000', '-b:a', '192k', '-movflags', '+faststart',
            str(temp_mp4),
        ])
        return {**finalize(temp_mp4, out), 'sfxCount': len(valid_events), 'musicBed': music_bed}
