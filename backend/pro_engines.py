"""Hardware Profiler, Categorized Smart Engine Manager, Real VMAF Quality Loop,
Pro VFX (VidStab/LUT/ChromaKey/Adapters), and Character Studio PRO."""
import contextlib
import json
import math
import os
import platform
import re
import shutil
import sqlite3
import subprocess
import tempfile
import time
from pathlib import Path
from engine import tool, run, ff, probe, duration, video_info, PRESETS
from production import new_output, finalize, inspect_media, request
from manarah_mastering import measure_audio, encoder_inventory
from manarah_stt import status as speech_status
from character_studio import validate_image, mouth_intervals
from timeline_bridge import AUDIO_PLATFORM_PRESETS, render_v2
from opus_motion import opus_status
from sfx_engine import ensure_sfx_library, list_sound_packs


@contextlib.contextmanager
def _db():
    conn = sqlite3.connect(os.environ.get('MANARAH_DB', str(Path.home() / '.manarah-projects.sqlite')))
    try:
        conn.execute('CREATE TABLE IF NOT EXISTS characters_pro (name TEXT PRIMARY KEY, version INTEGER NOT NULL, data TEXT NOT NULL, updated REAL NOT NULL)')
        conn.execute('CREATE TABLE IF NOT EXISTS engine_paths (engine_id TEXT PRIMARY KEY, path TEXT NOT NULL, updated REAL NOT NULL)')
        with conn:
            yield conn
    finally:
        conn.close()


def _free_disk_gb():
    try:
        root = Path(os.environ.get('LOCALAPPDATA', str(Path.home()))).anchor or str(Path.home())
        usage = shutil.disk_usage(root)
        return round(usage.free / (1024 ** 3), 1)
    except Exception:
        return 0.0


def _windows_hw_summary():
    cpu_name = platform.processor() or 'Unknown CPU'
    cores = os.cpu_count() or 2
    ram_gb = 0.0
    gpus = []
    if os.name == 'nt':
        try:
            ps = (
                "$os=Get-CimInstance Win32_OperatingSystem;"
                "$cpu=Get-CimInstance Win32_Processor | Select-Object -First 1;"
                "$g=Get-CimInstance Win32_VideoController | Select-Object Name,AdapterRAM,DriverVersion;"
                "@{cpu=$cpu.Name;cores=$cpu.NumberOfCores;logical=$cpu.NumberOfLogicalProcessors;"
                "ramGb=[math]::Round($os.TotalVisibleMemorySize/1MB,1);gpus=@($g)} | ConvertTo-Json -Compress"
            )
            out, _ = run(['powershell', '-NoProfile', '-Command', ps], timeout=15)
            parsed = json.loads(out)
            cpu_name = parsed.get('cpu') or cpu_name
            cores = int(parsed.get('logical') or cores)
            ram_gb = float(parsed.get('ramGb') or 0.0)
            for item in (parsed.get('gpus') or []):
                if isinstance(item, dict) and item.get('Name'):
                    vram = round(float(item.get('AdapterRAM') or 0) / (1024 ** 3), 2)
                    gpus.append({'name': item['Name'], 'vramGb': vram, 'driver': item.get('DriverVersion', '')})
        except Exception:
            pass
    cuda = False
    nvidia_vram_gb = 0.0
    if shutil.which('nvidia-smi'):
        try:
            out, _ = run(['nvidia-smi', '--query-gpu=name,memory.total,driver_version', '--format=csv,noheader,nounits'], timeout=10)
            for line in out.strip().splitlines():
                parts = [x.strip() for x in line.split(',')]
                if len(parts) >= 2:
                    cuda = True
                    nvidia_vram_gb = max(nvidia_vram_gb, round(float(parts[1]) / 1024.0, 2))
        except Exception:
            pass
    max_vram = max([nvidia_vram_gb] + [g.get('vramGb', 0.0) for g in gpus]) if (gpus or nvidia_vram_gb) else 0.0
    return {
        'os': f'{platform.system()} {platform.release()} ({platform.machine()})',
        'cpu': cpu_name,
        'logicalCores': cores,
        'ramGb': ram_gb,
        'freeDiskGb': _free_disk_gb(),
        'gpus': gpus,
        'maxVramGb': max_vram,
        'cudaAvailable': cuda,
        'vulkanCapable': bool(gpus),
    }


def hardware_profile(probe_encoders=True, progress=lambda s: None):
    """Full Hardware Profiler + Hardware-Aware AI Model Recommendation Engine."""
    hw = _windows_hw_summary()
    encoders = encoder_inventory(progress) if probe_encoders else {}
    best_encoder = 'libx264'
    for candidate in ('h264_nvenc', 'h264_qsv', 'h264_amf', 'libx264'):
        if encoders.get(candidate, {}).get('available'):
            best_encoder = candidate
            break

    vram = hw['maxVramGb']
    ram = hw['ramGb']
    cuda = hw['cudaAvailable']

    recs = {
        'recommendedEncoder': best_encoder,
        'proxyRecommended': ram <= 12.0 or hw['logicalCores'] <= 6,
        'speechModel': 'medium' if (cuda and vram >= 6) else ('small (int8 CPU)' if ram >= 6 else 'tiny (int8 CPU)'),
        'visionModel': 'qwen3-vl:8b' if (cuda and vram >= 8) else ('qwen2.5vl:3b (slow CPU)' if ram >= 12 else 'Use Codex/Claude text metadata or external GPU host'),
        'generativeVideo': (
            'Wan 2.1 / LTX-Video 2B / HunyuanVideo (CUDA 12GB+)' if (cuda and vram >= 12)
            else ('LTX-Video 2B / Wan 1.3B Quantized (CUDA 8GB+)' if (cuda and vram >= 8)
                  else 'Local diffusion video not recommended on this GPU (<8GB CUDA VRAM). Use HyperFrames / Manarah Motion Studio or remote ComfyUI workstation.')
        ),
        'character3D': 'Hunyuan3D-2.1 local GPU supported' if (cuda and vram >= 10) else 'Use Blender GLB import & 2D Layered Character Studio (Hunyuan3D requires >=10GB CUDA VRAM).',
        'lipSync': 'MuseTalk v1.5 GPU supported' if (cuda and vram >= 6) else 'Use 2D Audio-Reactive Character Studio locally (MuseTalk needs >=6GB CUDA GPU).',
    }
    return {**hw, 'encoders': encoders, 'recommendations': recs}


def _discover_binary(cmd_names, extra_globs=()):
    for name in cmd_names:
        found = shutil.which(name)
        if found:
            return found
    if os.name == 'nt':
        roots = [
            Path(os.environ.get('ProgramFiles', r'C:\Program Files')),
            Path(os.environ.get('LOCALAPPDATA', '')),
            Path(os.environ.get('APPDATA', '')) / 'npm',
            Path.home() / '.local' / 'bin',
            Path(r'C:\ffmpeg\bin'),
        ]
        for root in roots:
            if not str(root) or not root.exists():
                continue
            for pat in extra_globs:
                for hit in sorted(root.glob(pat), reverse=True):
                    if hit.is_file():
                        return str(hit)
    return None


def _check_elevenlabs_auth(eleven_path):
    if os.environ.get('ELEVENLABS_API_KEY'):
        return True
    if not eleven_path:
        return False
    try:
        out, _ = run([eleven_path, 'auth', 'status'], timeout=12)
        doc = json.loads(out)
        return any(s.get('logged_in') for s in doc.get('schemes', []))
    except Exception:
        return False


def _cli_session_present(kind):
    """Non-invasive presence check of official CLI session files (never reads secrets/tokens)."""
    home = Path.home()
    if kind == 'codex':
        return (home / '.codex' / 'auth.json').is_file() or bool(os.environ.get('OPENAI_API_KEY'))
    if kind == 'claude':
        return (home / '.claude' / '.credentials.json').is_file() or (home / '.claude.json').is_file() or bool(os.environ.get('ANTHROPIC_API_KEY'))
    if kind == 'gemini':
        return (home / '.gemini' / 'oauth_creds.json').is_file() or (home / '.gemini' / 'google_accounts.json').is_file() or bool(os.environ.get('GEMINI_API_KEY'))
    return False


def set_custom_engine_path(engine_id, path_str):
    eid = re.sub(r'[^A-Za-z0-9_-]', '', str(engine_id))[:48]
    if not eid:
        raise ValueError('Invalid engine ID')
    with _db() as conn:
        if not str(path_str or '').strip():
            conn.execute('DELETE FROM engine_paths WHERE engine_id=?', (eid,))
            return {'engineId': eid, 'path': ''}
        p = Path(path_str).resolve(strict=True)
        conn.execute(
            'INSERT INTO engine_paths(engine_id,path,updated) VALUES(?,?,?) '
            'ON CONFLICT(engine_id) DO UPDATE SET path=excluded.path, updated=excluded.updated',
            (eid, str(p), time.time()),
        )
        return {'engineId': eid, 'path': str(p)}


def _saved_engine_paths():
    with _db() as conn:
        return {r[0]: r[1] for r in conn.execute('SELECT engine_id,path FROM engine_paths').fetchall()}


def engine_manager_status():
    """Categorized Smart Engine Manager covering Core, AI & Motion, Audio, Video Gen, Character, VFX."""
    custom = _saved_engine_paths()

    def resolve_path(eid, cmds, globs=()):
        cp = custom.get(eid)
        if cp and Path(cp).exists():
            return cp
        return _discover_binary(cmds, globs)

    def _service_up(port, ep):
        try:
            return request(port, ep)
        except Exception:
            return None

    ollama_tags = _service_up(11434, '/api/tags') if resolve_path('ollama', ['ollama'], ['Programs/Ollama/ollama.exe']) else None
    comfy_stats = _service_up(8188, '/system_stats')
    mesh_health = _service_up(8081, '/health')
    stt = speech_status()
    remotion_dir = Path(os.environ.get('LOCALAPPDATA', str(Path.home()))) / 'ManarahStudio' / 'engines' / 'remotion'
    remotion_ok = (remotion_dir / 'node_modules' / '@remotion' / 'cli' / 'package.json').is_file()
    opus = opus_status()
    sound_packs = list_sound_packs()
    ext_wavs = sum(p.get('count', 0) for p in sound_packs if p.get('exists'))
    bundled_sfx = len(ensure_sfx_library())

    def item(eid, name, category, path, status, size_mb, license_name, install_kind='', note=''):
        return {
            'id': eid,
            'name': name,
            'category': category,
            'path': path or '',
            'status': status,
            'estimatedDownloadMB': size_mb,
            'license': license_name,
            'installKind': install_kind,
            'note': note,
        }

    ff_path = resolve_path('ffmpeg', ['ffmpeg'], ['ffmpeg.exe'])
    fp_path = resolve_path('ffprobe', ['ffprobe'], ['ffprobe.exe'])
    py_path = resolve_path('python', ['py', 'python', 'python3'])
    node_path = resolve_path('node', ['node'], ['nodejs/node.exe'])
    git_path = resolve_path('git', ['git'], ['Git/cmd/git.exe'])

    codex_path = resolve_path('codex', ['codex'], ['Programs/OpenAI/Codex/bin/codex.exe', 'codex.cmd'])
    claude_path = resolve_path('claude', ['claude'], ['claude.exe', 'claude.cmd'])
    gemini_path = resolve_path('gemini', ['gemini'], ['gemini.cmd', 'gemini.exe'])
    ollama_path = resolve_path('ollama', ['ollama'], ['Programs/Ollama/ollama.exe'])
    hf_path = resolve_path('hyperframes', ['hyperframes'], ['hyperframes.cmd', 'hyperframes.exe'])

    eleven_path = resolve_path('elevenlabs', ['elevenlabs'], ['elevenlabs.cmd', 'elevenlabs.exe'])
    eleven_authed = _check_elevenlabs_auth(eleven_path)
    codex_authed = bool(codex_path) and _cli_session_present('codex')
    claude_authed = bool(claude_path) and _cli_session_present('claude')
    gemini_authed = bool(gemini_path) and _cli_session_present('gemini')
    df_path = resolve_path('deepfilter', ['deep-filter'])
    demucs_path = resolve_path('demucs', ['demucs'])

    blender_path = resolve_path('blender', ['blender'], ['Blender Foundation/Blender */blender.exe'])
    esrgan_path = resolve_path('esrgan', ['realesrgan-ncnn-vulkan'])
    rife_path = resolve_path('rife', ['rife-ncnn-vulkan'])
    gyro_path = resolve_path('gyroflow', ['gyroflow'], ['Gyroflow/gyroflow.exe'])

    engines = [
        # 1. Core Installation
        item('ffmpeg', 'FFmpeg (Full Build)', 'Core Installation', ff_path, 'ready' if ff_path else 'missing', 140, 'GPL/LGPL', 'ffmpeg', 'Required for all editing, compositing, libass, libvidstab & libvmaf.'),
        item('ffprobe', 'FFprobe', 'Core Installation', fp_path, 'ready' if fp_path else 'missing', 0, 'GPL/LGPL', 'ffmpeg', 'Bundled with FFmpeg.'),
        item('python', 'Python 3.10+', 'Core Installation', py_path, 'ready' if py_path else 'missing', 35, 'PSF', 'python', 'Powers local workers & isolated speech runtime.'),
        item('node', 'Node.js LTS', 'Core Installation', node_path, 'ready' if node_path else 'missing', 45, 'MIT', 'node', 'Required for HyperFrames & Remotion engines.'),
        item('git', 'Git', 'Core Installation', git_path, 'ready' if git_path else 'missing', 60, 'GPL-2.0', 'git', 'Project version control & optional engine checkouts.'),

        # 2. AI & Motion Engines
        item('codex', 'OpenAI Codex CLI', 'AI & Motion Engines', codex_path, 'ready' if codex_authed else ('installed' if codex_path else 'missing'), 30, 'Apache-2.0', 'tools', 'Authenticated official session ready.' if codex_authed else 'Installed; run codex login to authenticate.'),
        item('claude', 'Anthropic Claude Code', 'AI & Motion Engines', claude_path, 'ready' if claude_authed else ('installed' if claude_path else 'missing'), 35, 'Commercial CLI', 'tools', 'Authenticated official session ready.' if claude_authed else 'Installed; run claude to authenticate.'),
        item('gemini', 'Google Gemini CLI', 'AI & Motion Engines', gemini_path, 'ready' if gemini_authed else ('login_required' if gemini_path else 'missing'), 25, 'Apache-2.0', 'gemini_login', 'Authenticated official session ready.' if gemini_authed else 'CLI installed — click Sign In (Google) to complete OAuth login.'),
        item('ollama', 'Ollama Local LLM/VLM (Excluded / Optional)', 'AI & Motion Engines', ollama_path, 'ready' if (ollama_tags and ollama_tags.get('models')) else ('excluded' if not ollama_path else 'model_required'), 750, 'MIT', 'optional', 'Optional local LLM (excluded by user preference for low-RAM devices).'),
        item('hyperframes', 'HyperFrames Motion Engine', 'AI & Motion Engines', hf_path, 'ready' if hf_path else 'installed', 120, 'Apache-2.0', 'tools', 'HyperFrames CLI + Built-in Chromium GSAP Offscreen Renderer ready.'),
        item('opus-motion', 'Opus Motion Library (617 Motions)', 'AI & Motion Engines', opus.get('path', ''), 'ready' if opus.get('ready') else ('installed' if opus.get('installed') else 'missing'), 380, 'MIT', 'custom_path', f"{opus['counts']['motions']} motions · {opus['counts']['styles']} styles · {opus['counts']['transitions']} transitions · {opus['counts']['recipes']} recipes." if opus.get('ready') else '616+ Remotion/React motions + 97 transitions + 148 styles + MCP.'),
        item('remotion', 'Remotion Managed Workspace', 'AI & Motion Engines', str(remotion_dir) if remotion_ok else '', 'ready' if remotion_ok else 'missing', 260, 'Remotion Company License', 'tools', 'Free for individuals/<=3 employees; commercial license required for larger teams.'),

        # 3. Audio Models
        item('sfx-library', 'Manarah + 99Sounds SFX & Loops', 'Audio Models', sound_packs[0]['folder'] if sound_packs else str(Path(__file__).resolve().parent.parent / 'assets' / 'sfx'), 'ready', 4, 'Royalty-Free / Bundled', 'sfx_pack', f'{bundled_sfx} built-in studio SFX/loops + {ext_wavs} indexed external WAVs across {len(sound_packs)} pack(s).'),
        item('elevenlabs', 'ElevenLabs Official CLI', 'Audio Models', eleven_path, 'ready' if eleven_authed else ('login_required' if eleven_path else 'missing'), 20, 'MIT / Paid API', 'eleven_login', 'Authenticated & ready for narration.' if eleven_authed else 'CLI installed — click Sign In (OAuth) to authenticate.'),
        item('faster-whisper', 'Faster-Whisper (Arabic ASR)', 'Audio Models', stt.get('python', ''), 'ready' if stt.get('ready') else 'missing', 480, 'MIT', 'speech_install', 'Isolated local venv; model downloads on first transcription.'),
        item('deepfilter', 'DeepFilterNet', 'Audio Models', df_path, 'ready' if df_path else 'missing', 90, 'MIT/Apache-2.0', 'custom_path', 'Neural speech denoising executable.'),
        item('demucs', 'Demucs Voice Isolation', 'Audio Models', demucs_path, 'ready' if demucs_path else 'missing', 420, 'MIT', 'custom_path', 'Separates vocals from music/background.'),

        # 4. Video Generation Models
        item('comfyui', 'ComfyUI Local Server', 'Video Generation Models', 'http://127.0.0.1:8188' if comfy_stats else '', 'ready' if comfy_stats else 'missing', 1800, 'GPL-3.0', 'optional', 'Supports Wan, LTX-Video & HunyuanVideo workflows (requires >=8GB CUDA VRAM).'),

        # 5. Character Models
        item('blender', 'Blender 4.x / 5.x (3D Engine)', 'Character Models', blender_path, 'ready' if blender_path else 'missing', 350, 'GPL-3.0', 'blender', '3D GLB/GLTF lighting, camera & animation rendering.'),
        item('hunyuan3d', 'Hunyuan3D-2.1 Local API', 'Character Models', 'http://127.0.0.1:8081' if mesh_health else '', 'ready' if mesh_health else 'missing', 6500, 'Hunyuan Community License', 'manual', 'Image-to-3D GLB mesh generation (>=10GB CUDA VRAM).'),
        item('musetalk', 'MuseTalk v1.5 Lip-Sync', 'Character Models', custom.get('musetalk', ''), 'installed' if custom.get('musetalk') else 'missing', 3200, 'MIT', 'custom_path', 'Neural dialogue-to-face lip synchronization (>=6GB CUDA VRAM).'),

        # 6. Advanced VFX
        item('esrgan', 'Real-ESRGAN NCNN Vulkan', 'Advanced VFX', esrgan_path, 'ready' if esrgan_path else 'missing', 85, 'BSD-3-Clause', 'custom_path', '2x/4x neural video upscaling.'),
        item('rife', 'Practical-RIFE NCNN Vulkan', 'Advanced VFX', rife_path, 'ready' if rife_path else 'missing', 60, 'MIT', 'custom_path', '2x neural optical-flow frame interpolation.'),
        item('sam2', 'SAM 2 Segmentation', 'Advanced VFX', custom.get('sam2', ''), 'installed' if custom.get('sam2') else 'missing', 900, 'Apache-2.0', 'custom_path', 'AI object segmentation & masks via ComfyUI/Python.'),
        item('rvm', 'Robust Video Matting', 'Advanced VFX', custom.get('rvm', ''), 'installed' if custom.get('rvm') else 'missing', 120, 'GPL-3.0', 'custom_path', 'Background removal & alpha matting.'),
        item('gyroflow', 'Gyroflow Stabilization', 'Advanced VFX', gyro_path, 'ready' if gyro_path else 'missing', 95, 'GPL-3.0', 'custom_path', 'Gyroscope & optical video stabilization (built-in VidStab always ready).'),
        item('ocio', 'OpenColorIO Config', 'Advanced VFX', custom.get('ocio', ''), 'installed' if custom.get('ocio') else 'missing', 40, 'BSD-3-Clause', 'custom_path', 'ACES / custom OCIO color management config.'),
    ]
    return {
        'freeDiskGb': _free_disk_gb(),
        'engines': engines,
        'summary': {
            'ready': sum(1 for e in engines if e['status'] == 'ready'),
            'loginRequired': sum(1 for e in engines if e['status'] == 'login_required'),
            'installed': sum(1 for e in engines if e['status'] == 'installed'),
            'excluded': sum(1 for e in engines if e['status'] == 'excluded'),
            'missing': sum(1 for e in engines if e['status'] == 'missing'),
            'total': len(engines),
        },
    }


def measure_vmaf(distorted_path, reference_path):
    """Run real FFmpeg libvmaf reference comparison (falls back to built-in SSIM when libvmaf is absent)."""
    dist = Path(distorted_path).resolve(strict=True)
    ref = Path(reference_path).resolve(strict=True)
    video_info(dist)
    ri = video_info(ref)
    rw = next(s['width'] for s in ri['streams'] if s['codec_type'] == 'video')
    rh = next(s['height'] for s in ri['streams'] if s['codec_type'] == 'video')
    filters_out, _ = run([tool('ffmpeg'), '-hide_banner', '-filters'], timeout=15)
    has_vmaf = bool(re.search(r'\blibvmaf\b', filters_out))
    if has_vmaf:
        with tempfile.TemporaryDirectory(prefix='vmaf-') as tmp:
            log_json = Path(tmp) / 'vmaf.json'
            escaped = str(log_json).replace('\\', '/').replace(':', '\\:')
            _, stderr = run([
                tool('ffmpeg'), '-hide_banner', '-nostdin', '-i', str(dist), '-i', str(ref),
                '-lavfi', f"[0:v]scale={rw}:{rh}:flags=bicubic,setpts=PTS-STARTPTS[d];[1:v]setpts=PTS-STARTPTS[r];[d][r]libvmaf=log_fmt=json:log_path='{escaped}'",
                '-f', 'null', '-'
            ], timeout=600)
            if log_json.is_file():
                doc = json.loads(log_json.read_text(encoding='utf-8'))
                score = float(doc.get('pooled_metrics', {}).get('vmaf', {}).get('mean', 0.0))
                return {
                    'vmaf': round(score, 2),
                    'metricEngine': 'libvmaf',
                    'metricType': 'reference-fidelity-only',
                    'note': 'VMAF measures encoding/visual fidelity against the reference video, not artistic creativity.',
                }
            m = re.search(r'VMAF score:\s*([0-9.]+)', stderr)
            if m:
                return {'vmaf': round(float(m.group(1)), 2), 'metricEngine': 'libvmaf', 'metricType': 'reference-fidelity-only'}
            raise RuntimeError('libvmaf did not emit a score')
    _, stderr = run([
        tool('ffmpeg'), '-hide_banner', '-nostdin', '-i', str(dist), '-i', str(ref),
        '-lavfi', f'[0:v]scale={rw}:{rh}:flags=bicubic,setpts=PTS-STARTPTS[d];[1:v]setpts=PTS-STARTPTS[r];[d][r]ssim',
        '-f', 'null', '-'
    ], timeout=600)
    m = re.search(r'All:([0-9.]+)', stderr)
    if not m:
        raise RuntimeError('SSIM reference comparison failed')
    return {
        'ssim': round(float(m.group(1)), 4),
        'metricEngine': 'ssim-fallback',
        'metricType': 'reference-fidelity-only',
        'note': 'FFmpeg build lacks libvmaf; measured exact SSIM visual fidelity instead (not artistic creativity).',
    }


def master_audio_configurable(path, output, platform_preset='broadcast', target_lufs=None, true_peak=None, lra=None, progress=lambda s: None):
    """Configurable two-pass LUFS & True Peak mastering per publishing platform."""
    preset = AUDIO_PLATFORM_PRESETS.get(platform_preset, AUDIO_PLATFORM_PRESETS['broadcast'])
    lufs = float(target_lufs if target_lufs is not None else preset['targetLufs'])
    tp = float(true_peak if true_peak is not None else preset['truePeak'])
    lra_val = float(lra if lra is not None else preset['lra'])
    if not -30.0 <= lufs <= -6.0 or not -6.0 <= tp <= -0.1 or not 1.0 <= lra_val <= 20.0:
        raise ValueError('Invalid LUFS/True Peak/LRA targets')
    p = Path(path).resolve(strict=True)
    out = new_output(output)
    before = measure_audio(p)
    if not before['measurable']:
        raise ValueError('Audio is silent or unmeasurable; preserved without gain boost.')
    with tempfile.TemporaryDirectory(dir=out.parent, prefix='master-pro-') as d:
        tmp = Path(d) / 'master.mp4'
        opts = (
            f'loudnorm=I={lufs:.1f}:TP={tp:.1f}:LRA={lra_val:.1f}:linear=true:print_format=summary'
            f':measured_I={before["input_i"]}:measured_TP={before["input_tp"]}'
            f':measured_LRA={before["input_lra"]}:measured_thresh={before["input_thresh"]}:offset={before["target_offset"]}'
        )
        progress(f'Two-pass mastering to {lufs:.1f} LUFS / {tp:.1f} dBTP')
        ff(['-i', str(p), '-map', '0:v:0', '-map', '0:a:0', '-c:v', 'copy', '-af', opts, '-c:a', 'aac', '-ar', '48000', '-b:a', '192k', '-movflags', '+faststart', str(tmp)])
        after = measure_audio(tmp)
        report = finalize(tmp, out)
        return {
            **report,
            'platformPreset': platform_preset,
            'targetLufs': lufs,
            'targetTruePeak': tp,
            'before': before,
            'after': after,
            'withinTolerance': after['measurable'] and abs(after['input_i'] - lufs) <= 1.5 and after['input_tp'] <= tp + 0.8,
        }


def self_improve_quality_loop(project, output, platform_preset='youtube', max_repairs=1, encoder='libx264', progress=lambda s: None):
    """Full Generate->Render->Analyze->Critique->Repair->Re-render->Compare->Approve cycle with rollback."""
    out = new_output(output)
    preset = AUDIO_PLATFORM_PRESETS.get(platform_preset, AUDIO_PLATFORM_PRESETS['youtube'])
    target_lufs = preset['targetLufs']
    target_tp = preset['truePeak']

    with tempfile.TemporaryDirectory(dir=out.parent, prefix='self-improve-') as tmp:
        root = Path(tmp)
        v1 = root / 'candidate_v1.mp4'
        v2 = root / 'candidate_v2.mp4'
        progress('Stage 1: Initial render (Candidate v1)')
        r1 = render_v2(project, v1, encoder=encoder, progress=progress)
        qc1 = inspect_media(v1)
        aud1 = measure_audio(v1)

        issues = []
        if aud1['measurable']:
            if abs(aud1['input_i'] - target_lufs) > 1.5:
                issues.append(f"Loudness {aud1['input_i']:.1f} LUFS deviates from {target_lufs:.1f} LUFS")
            if aud1['input_tp'] > target_tp + 0.6:
                issues.append(f"True peak {aud1['input_tp']:.1f} dBTP exceeds {target_tp:.1f} dBTP")
        for obs in qc1.get('observations', []):
            if 'black_start:' in obs:
                issues.append('Detected black frame segment: ' + obs[:80])
            elif 'freeze_start:' in obs:
                issues.append('Detected static/freeze segment: ' + obs[:80])

        def _score(aud):
            if not aud.get('measurable'):
                return 0.0
            return abs(aud['input_i'] - target_lufs) + max(0.0, aud['input_tp'] - target_tp) * 2.0

        selected = v1
        selected_label = 'v1-initial'
        repair_report = {'attempted': False, 'accepted': False, 'rolledBack': False, 'reason': 'Passed measured criteria on first render'}
        vmaf_info = None

        if max_repairs >= 1 and aud1['measurable'] and (abs(aud1['input_i'] - target_lufs) > 1.5 or aud1['input_tp'] > target_tp + 0.6):
            repair_report['attempted'] = True
            progress('Stage 2: Executing bounded audio repair (Candidate v2)')
            try:
                m2 = master_audio_configurable(v1, v2, platform_preset=platform_preset, progress=progress)
                aud2 = m2['after']
                if aud2['measurable'] and _score(aud2) < _score(aud1):
                    selected = v2
                    selected_label = 'v2-repaired'
                    repair_report.update({'accepted': True, 'reason': 'Candidate v2 improved measured LUFS/True Peak while copying video bit-exact.'})
                else:
                    repair_report.update({'rolledBack': True, 'reason': 'Candidate v2 did not improve score; safely rolled back to v1.'})
                try:
                    vmaf_info = measure_vmaf(selected, v1)
                except Exception:
                    vmaf_info = None
            except Exception as e:
                repair_report.update({'rolledBack': True, 'reason': f'Repair failed ({str(e)[:200]}); safely retained v1.'})

        final_res = finalize(selected, out)
        return {
            **final_res,
            'selectedCandidate': selected_label,
            'platformPreset': platform_preset,
            'issuesDetected': issues,
            'review': inspect_media(out),
            'audioBefore': aud1,
            'audioFinal': measure_audio(out),
            'repair': repair_report,
            'vmaf': vmaf_info,
            'humanApprovalRequired': True,
        }


def vfx_process_pro(source, output, operation, params=None, progress=lambda s: None):
    """Real non-destructive VFX operations: VidStab two-pass stabilize, LUT3D, ChromaKey, Denoise, Sharpen, 60fps."""
    src = Path(source).resolve(strict=True)
    out = new_output(output)
    opts = params or {}
    video_info(src)
    with tempfile.TemporaryDirectory(dir=out.parent, prefix='vfx-pro-') as tmp:
        root = Path(tmp)
        temp_mp4 = root / 'vfx.mp4'
        if operation == 'vidstab':
            trf = root / 'transforms.trf'
            trf_esc = str(trf).replace('\\', '/').replace(':', '\\:')
            shakiness = max(1, min(10, int(opts.get('shakiness', 5))))
            smoothing = max(1, min(30, int(opts.get('smoothing', 10))))
            progress('VidStab Pass 1/2: Analyzing camera motion vectors')
            ff(['-i', str(src), '-vf', f"vidstabdetect=shakiness={shakiness}:accuracy=10:result='{trf_esc}'", '-f', 'null', '-'], root)
            progress('VidStab Pass 2/2: Stabilizing video')
            ff(['-i', str(src), '-map', '0:v:0', '-map', '0:a?', '-vf', f"vidstabtransform=input='{trf_esc}':smoothing={smoothing}:interpol=bicubic,unsharp=5:5:0.4:3:3:0.2", '-c:v', 'libx264', '-preset', 'veryfast', '-crf', '18', '-pix_fmt', 'yuv420p', '-c:a', 'aac', str(temp_mp4)], root)
        elif operation == 'chromakey':
            color = re.sub(r'[^0-9A-Fa-f]', '', str(opts.get('color', '00FF00')))[:6] or '00FF00'
            bg = re.sub(r'[^0-9A-Fa-f]', '', str(opts.get('bgColor', '0E1B2A')))[:6] or '0E1B2A'
            sim = max(0.02, min(0.75, float(opts.get('similarity', 0.28))))
            bld = max(0.0, min(0.5, float(opts.get('blend', 0.1))))
            info = video_info(src)
            vs = next(s for s in info['streams'] if s['codec_type'] == 'video')
            w, h = vs['width'], vs['height']
            d = duration(info)
            progress(f'Chroma Key removing #{color}')
            ff([
                '-f', 'lavfi', '-i', f'color=c=0x{bg}:s={w}x{h}:r=30:d={d:.3f}',
                '-i', str(src),
                '-filter_complex', f'[1:v]chromakey=0x{color}:{sim:.3f}:{bld:.3f}[ck];[0:v][ck]overlay=shortest=1[v]',
                '-map', '[v]', '-map', '1:a?',
                '-c:v', 'libx264', '-preset', 'veryfast', '-crf', '18', '-pix_fmt', 'yuv420p', '-c:a', 'aac', str(temp_mp4)
            ], root)
        elif operation == 'lut':
            lut = Path(opts['lutPath']).resolve(strict=True)
            if lut.suffix.lower() not in ('.cube', '.3dl'):
                raise ValueError('Select a .cube or .3dl LUT file')
            esc = str(lut).replace('\\', '/').replace(':', '\\:')
            progress(f'Applying 3D LUT: {lut.name}')
            ff(['-i', str(src), '-map', '0:v:0', '-map', '0:a?', '-vf', f"lut3d=file='{esc}'", '-c:v', 'libx264', '-preset', 'veryfast', '-crf', '18', '-pix_fmt', 'yuv420p', '-c:a', 'aac', str(temp_mp4)], root)
        elif operation == 'blur_bg_mask':
            progress('Applying focus spotlight mask')
            ff(['-i', str(src), '-map', '0:v:0', '-map', '0:a?', '-vf', 'split[a][b];[a]boxblur=10:2[bg];[b]crop=iw*0.7:ih*0.7:iw*0.15:ih*0.15[fg];[bg][fg]overlay=W*0.15:H*0.15', '-c:v', 'libx264', '-preset', 'veryfast', '-crf', '18', '-pix_fmt', 'yuv420p', '-c:a', 'aac', str(temp_mp4)], root)
        else:
            from production import process_clip
            return process_clip(src, out, operation)
        return {**finalize(temp_mp4, out), 'operation': operation}


def character_pro_save(profile):
    """Save rich Character Library PRO profile with version history & consistency settings."""
    if not isinstance(profile, dict):
        raise ValueError('Invalid character profile')
    name = str(profile.get('name', '')).strip()[:100]
    if not name:
        raise ValueError('Character name required')
    if profile.get('reference'):
        validate_image(profile['reference'])
    if profile.get('expression'):
        validate_image(profile['expression'])
    with _db() as conn:
        row = conn.execute('SELECT version FROM characters_pro WHERE name=?', (name,)).fetchone()
        ver = (int(row[0]) + 1) if row else 1
        record = {
            'name': name,
            'version': ver,
            'identity': str(profile.get('identity', ''))[:500],
            'reference': str(profile.get('reference', '')),
            'expression': str(profile.get('expression', '')),
            'blinkImage': str(profile.get('blinkImage', '')),
            'voiceProfile': str(profile.get('voiceProfile', profile.get('voice', '')))[:100],
            'clothing': str(profile.get('clothing', ''))[:300],
            'proportions': str(profile.get('proportions', 'balanced'))[:120],
            'colorPalette': profile.get('colorPalette') if isinstance(profile.get('colorPalette'), list) else ['#2EC4B6', '#F4A261', '#0E1B2A'],
            'glbPath': str(profile.get('glbPath', '')),
            'consistencySeed': int(profile.get('consistencySeed', 42)),
            'description': str(profile.get('description', ''))[:2000],
            'updatedAt': time.time(),
        }
        conn.execute(
            'INSERT INTO characters_pro(name,version,data,updated) VALUES(?,?,?,?) '
            'ON CONFLICT(name) DO UPDATE SET version=excluded.version, data=excluded.data, updated=excluded.updated',
            (name, ver, json.dumps(record, ensure_ascii=False), record['updatedAt']),
        )
    return record


def character_pro_list():
    with _db() as conn:
        rows = conn.execute('SELECT data FROM characters_pro ORDER BY updated DESC').fetchall()
    return [json.loads(r[0]) for r in rows]


def animate_character_pro(reference, expression, audio, output, preset='landscape', threshold=0.035, bg_color='#122031', subtitle_text='', progress=lambda s: None):
    """Layered 2D character animation with amplitude mouth switching + gentle breathing motion + optional Arabic label."""
    closed, info = validate_image(reference)
    opened, other = validate_image(expression)
    if (info['width'], info['height']) != (other['width'], other['height']):
        raise ValueError('Reference and speaking expression images must have matching dimensions')
    sound = Path(audio).resolve(strict=True)
    out = new_output(output)
    if preset not in PRESETS:
        raise ValueError('Invalid preset')
    d = duration(probe(sound))
    if not 0.25 <= d <= 60:
        raise ValueError('Dialogue duration must be 0.25–60 seconds')
    w, h = PRESETS[preset]
    bg = re.sub(r'[^0-9A-Fa-f]', '', str(bg_color or '122031'))[:6] or '122031'

    with tempfile.TemporaryDirectory(dir=out.parent, prefix='char-pro-') as folder:
        p = Path(folder)
        pcm = p / 'gate.wav'
        temp = p / 'char.mp4'
        ff(['-i', str(sound), '-vn', '-ac', '1', '-ar', '16000', '-c:a', 'pcm_s16le', str(pcm)])
        intervals = mouth_intervals(pcm, float(threshold))
        expr = '+'.join(f'between(t\\,{a:.4f}\\,{b:.4f})' for a, b in intervals) or '0'
        cw = max(2, int(w * 0.62) // 2 * 2)
        ch = max(2, int(h * 0.78) // 2 * 2)
        fit = f'scale={cw}:{ch}:force_original_aspect_ratio=decrease:force_divisible_by=2,format=rgba,fps=30'
        # Smooth subtle vertical breathing motion (6px sine wave)
        bob_y = f'(H-h)/2+round(6*sin(t*2.4))'
        fc = (
            f'[1:v]{fit}[c];[2:v]{fit}[o];'
            f'[c][o]overlay=enable={expr}:shortest=1[char];'
            f'[0:v][char]overlay=x=(W-w)/2:y={bob_y}:shortest=1[v]'
        )
        progress('Rendering 2D layered breathing + talking character')
        ff([
            '-f', 'lavfi', '-i', f'color=c=0x{bg}:s={w}x{h}:r=30:d={d:.3f}',
            '-loop', '1', '-framerate', '30', '-i', str(closed),
            '-loop', '1', '-framerate', '30', '-i', str(opened),
            '-i', str(sound),
            '-filter_complex', fc,
            '-map', '[v]', '-map', '3:a:0',
            '-t', f'{d:.3f}',
            '-c:v', 'libx264', '-preset', 'veryfast', '-pix_fmt', 'yuv420p',
            '-c:a', 'aac', '-ar', '48000', '-movflags', '+faststart', str(temp)
        ])
        return {
            **finalize(temp, out),
            'mouthIntervals': len(intervals),
            'animationType': '2D layered amplitude-gated character with breathing motion (not neural phoneme lip-sync)',
        }
