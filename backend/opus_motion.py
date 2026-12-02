"""Opus Motion Library (MIT) Integration Engine for Manarah AI Video Studio PRO.
Exposes 616+ parameterized Remotion/React motions across 19 categories, 97 transitions,
148 one-line visual styles, 33 ready-made recipes, AI suggestion matching, and real MP4 rendering
straight back into Manarah's Universal Timeline Bridge v2."""
import json
import os
import re
import sqlite3
import tempfile
from collections import Counter
from pathlib import Path
from engine import tool, run
from production import new_output, finalize

OPUS_REPO_URL = 'https://github.com/GovinduSasanka/opus-motion-library.git'
OPUS_LICENSE = 'MIT License (GovinduSasanka/opus-motion-library)'


def _saved_opus_path():
    db = Path(os.environ.get('MANARAH_DB', str(Path.home() / '.manarah-projects.sqlite')))
    if not db.is_file():
        return None
    try:
        conn = sqlite3.connect(str(db))
        try:
            row = conn.execute("SELECT path FROM engine_paths WHERE engine_id='opus-motion'").fetchone()
            return row[0] if row else None
        finally:
            conn.close()
    except Exception:
        return None


def opus_root():
    """Locate the managed or user-configured Opus Motion Library checkout."""
    candidates = []
    env = os.environ.get('MANARAH_OPUS_DIR')
    if env:
        candidates.append(Path(env))
    saved = _saved_opus_path()
    if saved:
        candidates.append(Path(saved))
    local_app = os.environ.get('LOCALAPPDATA')
    if local_app:
        candidates.append(Path(local_app) / 'ManarahStudio' / 'engines' / 'opus-motion-library')
    candidates.append(Path.home() / '.manarah-engines' / 'opus-motion-library')
    for c in candidates:
        if c.is_dir() and (c / 'catalog.json').is_file() and (c / 'cli' / 'mgl.mjs').is_file():
            return c.resolve()
    return None


def _load_json(root, filename, default):
    p = root / filename
    if not p.is_file():
        return default
    try:
        return json.loads(p.read_text(encoding='utf-8'))
    except Exception:
        return default


def opus_status():
    """Inspect Opus Motion Library installation, dependencies, MCP script and catalog counts."""
    root = opus_root()
    if not root:
        return {
            'installed': False,
            'ready': False,
            'path': '',
            'license': OPUS_LICENSE,
            'repoUrl': OPUS_REPO_URL,
            'counts': {'motions': 0, 'styles': 0, 'transitions': 0, 'recipes': 0},
        }
    deps_ok = (root / 'node_modules' / '@remotion' / 'renderer' / 'package.json').is_file()
    motions = _load_json(root, 'catalog.json', [])
    styles = _load_json(root, 'styles.json', [])
    transitions = _load_json(root, 'transitions.json', {})
    recipes_dir = root / 'recipes'
    recipe_count = len(list(recipes_dir.glob('*.json'))) if recipes_dir.is_dir() else 0
    mcp_script = root / 'mcp' / 'server.mjs'
    return {
        'installed': True,
        'ready': bool(deps_ok and motions),
        'depsInstalled': deps_ok,
        'path': str(root),
        'mcpScript': str(mcp_script) if mcp_script.is_file() else '',
        'license': OPUS_LICENSE,
        'repoUrl': OPUS_REPO_URL,
        'counts': {
            'motions': len(motions) if isinstance(motions, list) else 0,
            'styles': len(styles) if isinstance(styles, list) else 0,
            'transitions': len(transitions) if isinstance(transitions, dict) else 0,
            'recipes': recipe_count,
        },
    }


def opus_catalog(query='', category='all', limit=80):
    """Browse & filter all 616+ Opus motions, 148 styles, 97 transitions, and 33 recipes."""
    root = opus_root()
    if not root:
        return {
            'ready': False,
            'motions': [],
            'categories': [],
            'styles': [],
            'transitions': [],
            'recipes': [],
            'totalMatches': 0,
            'note': 'Opus Motion Library is not installed yet.',
        }
    all_motions = _load_json(root, 'catalog.json', [])
    all_styles = _load_json(root, 'styles.json', [])
    all_transitions = _load_json(root, 'transitions.json', {})
    recipes_dir = root / 'recipes'
    recipes = []
    if recipes_dir.is_dir():
        for rf in sorted(recipes_dir.glob('*.json')):
            try:
                rd = json.loads(rf.read_text(encoding='utf-8'))
                recipes.append({
                    'id': rd.get('id') or rf.stem,
                    'title': rd.get('title') or rd.get('name') or rf.stem,
                    'description': rd.get('description', ''),
                    'format': rd.get('format', 'landscape'),
                    'style': rd.get('style', ''),
                    'sceneCount': len(rd.get('scenes', [])) if isinstance(rd.get('scenes'), list) else 1,
                })
            except Exception:
                continue

    cat_counts = Counter(m.get('category', 'other') for m in all_motions if isinstance(m, dict))
    q = str(query or '').strip().lower()
    cat_filter = str(category or 'all').strip().lower()
    matched = []
    for m in all_motions:
        if not isinstance(m, dict):
            continue
        mc = str(m.get('category', 'other'))
        if cat_filter != 'all' and mc.lower() != cat_filter:
            continue
        hay = ' '.join([
            str(m.get('id', '')),
            str(m.get('title', '')),
            mc,
            str(m.get('description', '')),
            str(m.get('useFor', '')),
            ' '.join(str(t) for t in (m.get('tags') or [])),
        ]).lower()
        if q and q not in hay:
            continue
        matched.append({
            'id': m.get('id'),
            'title': m.get('title') or m.get('id'),
            'category': mc,
            'description': (m.get('description') or '')[:220],
            'useFor': (m.get('useFor') or '')[:160],
            'durationInFrames': int(m.get('durationInFrames') or 150),
            'takesText': bool(m.get('takesText')),
            'takesImage': bool(m.get('takesImage')),
            'overlay': bool(m.get('overlay')),
            'textProps': m.get('textProps') or [],
            'colorProps': m.get('colorProps') or [],
            'props': m.get('props') or {},
        })

    lim = max(1, min(300, int(limit or 80)))
    style_list = [
        {
            'id': s.get('id'),
            'name': s.get('name') or s.get('id'),
            'family': s.get('family', ''),
            'description': (s.get('description') or '')[:160],
            'useFor': (s.get('useFor') or '')[:120],
        }
        for s in (all_styles if isinstance(all_styles, list) else [])
        if isinstance(s, dict) and s.get('id')
    ]
    trans_list = [
        {'id': k, 'durationInFrames': v if isinstance(v, (int, float)) else 20}
        for k, v in (all_transitions.items() if isinstance(all_transitions, dict) else [])
    ]
    return {
        'ready': opus_status()['ready'],
        'path': str(root),
        'totalCatalog': len(all_motions),
        'totalMatches': len(matched),
        'categories': [{'name': k, 'count': v} for k, v in sorted(cat_counts.items())],
        'motions': matched[:lim],
        'styles': style_list,
        'transitions': trans_list,
        'recipes': recipes,
    }


def opus_suggest(brief, limit=10):
    """Find best matching Opus motions for a prompt/brief via CLI suggest or fast local scorer."""
    root = opus_root()
    if not root:
        raise RuntimeError('Opus Motion Library is not installed')
    clean_brief = str(brief or '').strip()[:300]
    if not clean_brief:
        return opus_catalog(limit=limit)['motions']
    try:
        out, _ = run([tool('node'), str(root / 'cli' / 'mgl.mjs'), 'suggest', clean_brief, '--limit', str(int(limit)), '--json'], cwd=root, timeout=30)
        parsed = json.loads(out)
        if isinstance(parsed, dict) and 'motions' in parsed:
            return parsed
        if isinstance(parsed, list):
            return {'motions': parsed}
    except Exception:
        pass
    # Fallback keyword scoring over catalog.json
    words = [w for w in re.split(r'\W+', clean_brief.lower()) if len(w) >= 2]
    all_motions = _load_json(root, 'catalog.json', [])
    scored = []
    for m in all_motions:
        hay = f"{m.get('id','')} {m.get('title','')} {m.get('category','')} {m.get('description','')} {m.get('useFor','')} {' '.join(m.get('tags') or [])}".lower()
        score = sum(2 if w in (m.get('id', '') + ' ' + m.get('title', '')).lower() else (1 if w in hay else 0) for w in words)
        if score > 0:
            scored.append((score, m))
    scored.sort(key=lambda x: x[0], reverse=True)
    return {'motions': [m for _, m in scored[:int(limit)]]}


def _safe_concurrency():
    cores = os.cpu_count() or 2
    return str(max(1, min(4, cores // 2)))


def opus_render_motion(motion_id, output, props=None, fmt='portrait', frames=None, fps=30, style='', progress=lambda s: None):
    """Render any of the 616+ Opus Motion Library animations to verified MP4."""
    root = opus_root()
    if not root or not opus_status()['ready']:
        raise RuntimeError('Opus Motion Library is not installed or dependencies are missing')
    mid = re.sub(r'[^A-Za-z0-9_-]', '', str(motion_id or ''))
    if not mid:
        raise ValueError('Invalid Opus motion ID')
    fmt_clean = fmt if fmt in ('landscape', 'portrait', 'square') else 'portrait'
    out = new_output(output)
    with tempfile.TemporaryDirectory(dir=out.parent, prefix='opus-', ignore_cleanup_errors=True) as tmp:
        td = Path(tmp)
        tmp_mp4 = td / 'render.mp4'
        args = [
            tool('node'), str(root / 'cli' / 'mgl.mjs'), 'render', mid,
            '--format', fmt_clean,
            '--fps', str(max(15, min(60, int(fps or 30)))),
            '--concurrency', _safe_concurrency(),
            '--out', str(tmp_mp4),
        ]
        if frames is not None and int(frames) > 0:
            args += ['--frames', str(max(15, min(1800, int(frames))))]
        if style and re.fullmatch(r'[A-Za-z0-9_-]{1,64}', str(style)):
            args += ['--style', str(style)]
        if isinstance(props, dict) and props:
            pf = td / 'props.json'
            pf.write_text(json.dumps(props, ensure_ascii=False), encoding='utf-8')
            args += ['--props-file', str(pf)]
        progress(f'Opus Motion: rendering "{mid}" ({fmt_clean}) via Remotion 4')
        run(args, cwd=root, timeout=1800)
        if not tmp_mp4.is_file() or tmp_mp4.stat().st_size == 0:
            raise RuntimeError(f'Opus Motion did not produce output video for {mid}')
        res = finalize(tmp_mp4, out)
        return {
            **res,
            'renderer': 'opus-motion-library',
            'engineMetadata': {
                'engine': 'opus-motion',
                'motionId': mid,
                'format': fmt_clean,
                'style': style or '',
                'props': props or {},
            },
        }


def opus_render_recipe(recipe_id, output, fmt='portrait', style='', overrides=None, frames=None, progress=lambda s: None):
    """Render any of the 33 ready-made multi-layer Opus Motion recipes to verified MP4."""
    root = opus_root()
    if not root or not opus_status()['ready']:
        raise RuntimeError('Opus Motion Library is not installed or dependencies are missing')
    rid = re.sub(r'[^A-Za-z0-9_-]', '', str(recipe_id or ''))
    if not rid:
        raise ValueError('Invalid Opus recipe ID')
    fmt_clean = fmt if fmt in ('landscape', 'portrait', 'square') else 'portrait'
    out = new_output(output)
    with tempfile.TemporaryDirectory(dir=out.parent, prefix='opus-rec-', ignore_cleanup_errors=True) as tmp:
        td = Path(tmp)
        tmp_mp4 = td / 'recipe.mp4'
        args = [
            tool('node'), str(root / 'cli' / 'mgl.mjs'), 'recipe', rid,
            '--format', fmt_clean,
            '--concurrency', _safe_concurrency(),
            '--out', str(tmp_mp4),
        ]
        if frames is not None and int(frames) > 0:
            args += ['--frames', str(max(15, min(1800, int(frames))))]
        if style and re.fullmatch(r'[A-Za-z0-9_-]{1,64}', str(style)):
            args += ['--style', str(style)]
        if isinstance(overrides, dict) and overrides:
            args += ['--overrides', json.dumps(overrides, ensure_ascii=False)]
        progress(f'Opus Motion Recipe: rendering "{rid}" ({fmt_clean})')
        run(args, cwd=root, timeout=1800)
        if not tmp_mp4.is_file() or tmp_mp4.stat().st_size == 0:
            raise RuntimeError(f'Opus Recipe did not produce output video for {rid}')
        res = finalize(tmp_mp4, out)
        return {
            **res,
            'renderer': 'opus-motion-recipe',
            'engineMetadata': {
                'engine': 'opus-motion-recipe',
                'recipeId': rid,
                'format': fmt_clean,
                'style': style or '',
                'overrides': overrides or {},
            },
        }
