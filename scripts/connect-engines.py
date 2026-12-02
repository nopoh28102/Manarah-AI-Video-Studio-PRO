"""Discover, register and live-verify all local engines (excluding Ollama) in Manarah live DB."""
import json
import os
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / 'backend'))

os.environ.setdefault(
    'MANARAH_DB',
    str(Path(os.environ.get('APPDATA', str(Path.home()))) / 'manarah-ai-video-studio-pro' / 'projects.sqlite'),
)

from engine import tool
from pro_engines import set_custom_engine_path, engine_manager_status
from motion_studio import remotion_inspect
from orchestrator import invoke_provider

CANDIDATES = {
    'ffmpeg': [r'C:\ffmpeg\bin\ffmpeg.exe'],
    'ffprobe': [r'C:\ffmpeg\bin\ffprobe.exe'],
    'blender': sorted([str(p) for p in Path(r'C:\Program Files').glob('Blender Foundation/Blender */blender.exe')], reverse=True),
    'hyperframes': [os.path.join(os.environ.get('APPDATA', ''), 'npm', 'hyperframes.cmd')],
    'elevenlabs': [os.path.join(os.environ.get('APPDATA', ''), 'npm', 'elevenlabs.cmd')],
    'gemini': [os.path.join(os.environ.get('APPDATA', ''), 'npm', 'gemini.cmd')],
    'codex': [os.path.join(os.environ.get('LOCALAPPDATA', ''), 'Programs', 'OpenAI', 'Codex', 'bin', 'codex.exe')],
    'claude': [os.path.join(os.environ.get('USERPROFILE', ''), '.local', 'bin', 'claude.exe')],
    'node': [r'C:\Program Files\nodejs\node.exe'],
    'git': [r'C:\Program Files\Git\cmd\git.exe'],
}

print('=== 1. REGISTERING ENGINE PATHS IN LIVE APP DB ===')
print('DB:', os.environ['MANARAH_DB'])
Path(os.environ['MANARAH_DB']).parent.mkdir(parents=True, exist_ok=True)
for eid, paths in CANDIDATES.items():
    for p in paths:
        if p and Path(p).is_file():
            set_custom_engine_path(eid, p)
            print(f'  SAVED {eid:12s} -> {p}')
            break

print('\n=== 2. LIVE BLENDER 5.3 RENDER CHECK ===')
try:
    bl = tool('blender')
    with tempfile.TemporaryDirectory() as d:
        script = Path(d) / 'check_blender.py'
        out_prefix = str(Path(d) / 'frame_').replace('\\', '/')
        script.write_text(
            'import bpy\n'
            'bpy.ops.wm.read_factory_settings(use_empty=False)\n'
            's = bpy.context.scene\n'
            "engines = [e.identifier for e in bpy.types.RenderSettings.bl_rna.properties['engine'].enum_items]\n"
            "print('BLENDER_ENGINES:', engines)\n"
            "s.render.engine = 'BLENDER_EEVEE' if 'BLENDER_EEVEE' in engines else ('BLENDER_EEVEE_NEXT' if 'BLENDER_EEVEE_NEXT' in engines else engines[0])\n"
            's.render.resolution_x = 320; s.render.resolution_y = 180\n'
            f"s.render.filepath = '{out_prefix}'\n"
            's.frame_start = 1; s.frame_end = 1\n'
            'bpy.ops.render.render(animation=True)\n',
            encoding='utf-8',
        )
        p = subprocess.run([bl, '-b', '-Y', '--python-exit-code', '1', '--python', str(script)], capture_output=True, text=True, timeout=60)
        for line in (p.stdout + '\n' + p.stderr).splitlines():
            if any(k in line for k in ('BLENDER_ENGINES', 'Saved:', 'Error', 'Exception')):
                print(' ', line)
        png = Path(d) / 'frame_0001.png'
        print(f'  BLENDER_EXIT={p.returncode} PNG_OK={png.is_file()} SIZE={png.stat().st_size if png.is_file() else 0}')
except Exception as e:
    print('  BLENDER_ERR:', e)

print('\n=== 3. REMOTION WORKSPACE CHECK ===')
rem_dir = Path(os.environ.get('LOCALAPPDATA', '')) / 'ManarahStudio' / 'engines' / 'remotion'
if rem_dir.is_dir():
    print(' ', json.dumps(remotion_inspect(rem_dir), ensure_ascii=False))

print('\n=== 4. GEMINI CLI CHECK ===')
try:
    gem = tool('gemini')
    pv = subprocess.run([gem, '--version'], capture_output=True, text=True, timeout=20)
    print('  GEMINI_VERSION:', (pv.stdout or pv.stderr).strip())
    res = invoke_provider('gemini', 'Return ONLY JSON: {"status":"ok","engine":"gemini","arabic":"منارة"}', timeout=45, retries=0)
    print('  GEMINI_LIVE_AUTH_PASS:', json.dumps(res, ensure_ascii=False))
except Exception as e:
    print('  GEMINI_STATUS:', str(e)[:300])

print('\n=== 5. FINAL ENGINE MANAGER INVENTORY ===')
mgr = engine_manager_status()
print('  SUMMARY:', mgr['summary'])
for e in mgr['engines']:
    print(f"  [{e['status']:14s}] {e['id']:15s} | {e['path']}")
