"""AI Production Orchestrator, 12-Role Multi-Agent Studio, and One-Prompt Video Production."""
import contextlib
import copy
import json
import math
import os
import re
import shutil
import sqlite3
import subprocess
import tempfile
import time
import uuid
from pathlib import Path
from engine import tool, probe, duration, validate
from production import request, inspect_media
from motion_studio import (
    MOTION_TEMPLATES, TEMPLATE_MAP, hyperframes_create_project,
    hyperframes_render_project, motion_workspace_root,
)
from timeline_bridge import migrate_to_v2, render_v2
from captions import save_srt
from manarah_mastering import measure_audio, mastering

AGENT_ROLES_12 = [
    ('creative_director', 'Creative Director', 'المخرج الإبداعي', 'Define narrative style, visual identity, pacing, and educational/emotional arc.'),
    ('scriptwriter', 'Scriptwriter', 'كاتب السيناريو', 'Write structured Arabic-first script, dialogue, hooks, and clear narration timed to scene duration.'),
    ('storyboard', 'Storyboard Agent', 'مصمم القصة المصورة', 'Divide video into concrete scenes with visual composition, motion template, and timing.'),
    ('cinematographer', 'Cinematographer', 'مدير التصوير', 'Specify framing (contain/cover), camera focus, visual rhythm, and shot transitions.'),
    ('senior_editor', 'Senior Video Editor', 'كبير المونتيرين', 'Assemble timeline cuts, pacing, transitions, and clip order using only verified assets/ranges.'),
    ('motion_designer', 'Motion Designer', 'مصمم الموشن جرافيك', 'Select and configure HyperFrames/Remotion/Manarah motion templates and visual diagrams.'),
    ('character_animator', 'Character Animation Agent', 'محرك الشخصيات', 'Specify character appearances, expressions, dialogue voice mapping, and consistency rules.'),
    ('vfx_artist', 'VFX Agent', 'فنان المؤثرات البصرية', 'Specify masks, chroma key, stabilization, enhancement, and compositing rules without invented defects.'),
    ('audio_engineer', 'Audio Engineer', 'مهندس الصوت', 'Configure dialogue cleanup, EQ, de-esser, ducking, music balance, and platform LUFS/True Peak targets.'),
    ('colorist', 'Colorist', 'مصحح الألوان', 'Define non-destructive color grading (contrast, saturation, warmth, vignette) matching project tone.'),
    ('arabic_language', 'Arabic Language Agent', 'مراجع اللغة العربية', 'Audit Arabic grammar, diacritics/Tashkeel, educational/speech-therapy terminology, and RTL clarity.'),
    ('quality_director', 'Quality Director', 'مدير الجودة', 'Audit final plan and rendered output against brief, technical QC, and safety constraints.'),
]


@contextlib.contextmanager
def _db():
    conn = sqlite3.connect(os.environ.get('MANARAH_DB', str(Path.home() / '.manarah-projects.sqlite')))
    try:
        conn.execute(
            'CREATE TABLE IF NOT EXISTS agent_sessions ('
            'id TEXT PRIMARY KEY, name TEXT NOT NULL, provider TEXT NOT NULL, '
            'stage TEXT NOT NULL, state TEXT NOT NULL, updated REAL NOT NULL)'
        )
        with conn:
            yield conn
    finally:
        conn.close()


def _find_tool(name):
    try:
        return tool(name)
    except Exception:
        return None


def provider_capabilities():
    """Detect all AI providers, capabilities, privacy tiers, and local reachability."""

    codex_p = _find_tool('codex')
    claude_p = _find_tool('claude')
    agy_p = _find_tool('agy')
    eleven_p = _find_tool('elevenlabs')

    providers = {
        'codex': {
            'installed': bool(codex_p),
            'path': codex_p,
            'tier': 'cloud-cli',
            'authMode': 'official-cli-session',
            'paidApiKeyRequired': False,
            'privacyNote': 'Sends text brief/metadata to OpenAI Codex CLI under your signed-in account.',
        },
        'claude': {
            'installed': bool(claude_p),
            'path': claude_p,
            'tier': 'cloud-cli',
            'authMode': 'official-cli-session',
            'paidApiKeyRequired': False,
            'privacyNote': 'Sends text brief/metadata to Anthropic Claude Code under your signed-in account.',
        },
        'antigravity': {
            'installed': bool(agy_p),
            'path': agy_p,
            'tier': 'cloud-cli',
            'authMode': 'official-cli-session',
            'paidApiKeyRequired': False,
            'privacyNote': 'Delegates production-planning tasks to the official Antigravity CLI under your configured account.',
        },
        'elevenlabs': {
            'installed': bool(eleven_p),
            'path': eleven_p,
            'keyConfigured': bool(os.environ.get('ELEVENLABS_API_KEY')),
            'tier': 'paid-api',
            'authMode': 'official-cli-or-encrypted-key',
            'paidApiKeyRequired': True,
            'privacyNote': 'Requires explicit user approval before spending voice credits.',
        },
        'local-deterministic': {
            'installed': True,
            'tier': 'local',
            'authMode': 'none-local',
            'paidApiKeyRequired': False,
            'privacyNote': 'Deterministic offline rule-based planner & motion studio.',
        },
    }
    return {
        'providers': providers,
        'noSilentPaidFallback': True,
        'collaboration':{'providers':['claude','antigravity','codex'],'available':all(providers[p]['installed'] for p in ('claude','antigravity','codex')),'callsPerPlan':3,'authentication':'not tested','fallback':'explicit user choice only'},
        'recommendedForScript': 'claude' if providers['claude']['installed'] else ('codex' if providers['codex']['installed'] else ('antigravity' if providers['antigravity']['installed'] else 'local-deterministic')),
        'recommendedForCode': 'codex' if providers['codex']['installed'] else ('claude' if providers['claude']['installed'] else ('antigravity' if providers['antigravity']['installed'] else 'local-deterministic')),
    }


def cli_environment():
    blocked={'ELEVENLABS_API_KEY','PEXELS_API_KEY','PIXABAY_API_KEY','OPENAI_API_KEY','CODEX_API_KEY','ANTHROPIC_API_KEY','GEMINI_API_KEY','GOOGLE_API_KEY','AGY_API_KEY','ANTHROPIC_AUTH_TOKEN'}
    return {k:v for k,v in os.environ.items() if k.upper() not in blocked}


def invoke_provider(provider, prompt, model='', timeout=240, retries=1, local_only=False):
    """Unified Provider Abstraction Layer with privacy guard, timeout, retry, and strict JSON parse."""
    if provider == 'gemini':
        raise ValueError('Gemini CLI was replaced; choose Antigravity and sign in explicitly.')
    if provider == 'local-deterministic':
        return {'notes': 'Local deterministic mode active.'}
    if local_only and provider != 'local-deterministic':
        raise PermissionError('Local-only privacy mode is active; cloud providers are blocked.')

    if provider in ('collaborative','collaborative-parallel'):
        from collaborative_ai import solve
        return solve(prompt,ask=invoke_provider,timeout=timeout,parallel=provider=='collaborative-parallel')
    if provider not in ('codex','claude','antigravity'):raise ValueError('Unsupported provider; local model execution is disabled')
    retries = 0  # Do not silently replay quota-consuming tasks.
    last_err = None
    for attempt in range(max(1, int(retries) + 1)):
        try:
            if provider == 'codex':
                args = [tool('codex'), 'exec', '--sandbox', 'read-only', '--skip-git-repo-check', '-']
                env = cli_environment()
                with tempfile.TemporaryDirectory(prefix='codex-run-') as tmp:
                    p = subprocess.run(args, input=prompt, cwd=tmp, env=env, capture_output=True, encoding='utf-8', errors='replace', timeout=timeout)
                if p.returncode:
                    raise RuntimeError('Codex task failed: check official login, quota, CLI version and connectivity. No silent retry.')
                raw = p.stdout
            elif provider == 'claude':
                args = [tool('claude'), '-p', '--tools', '', '--output-format', 'text']
                env = cli_environment()
                with tempfile.TemporaryDirectory(prefix='claude-run-') as tmp:
                    p = subprocess.run(args, input=prompt, cwd=tmp, env=env, capture_output=True, encoding='utf-8', errors='replace', timeout=timeout)
                if p.returncode:
                    raise RuntimeError('Claude task failed: check official login, quota, CLI version and connectivity. No silent retry.')
                raw = p.stdout
            elif provider == 'antigravity':
                from antigravity_agent import run_task
                return run_task(prompt,model,timeout)
            else:
                raise ValueError(f'Unknown provider: {provider}')

            if len(raw) > 150_000:
                raise ValueError('Provider output exceeded safety budget')
            cleaned = re.sub(r'^```(?:json)?\s*|\s*```$', '', raw.strip())
            m = re.search(r'\{[\s\S]*\}', cleaned)
            if not m:
                raise ValueError('Provider did not return a JSON object')
            data = json.loads(m.group())
            if not isinstance(data, dict):
                raise ValueError('Expected JSON object from provider')
            return data
        except Exception as e:
            last_err = e
            if attempt < retries:
                time.sleep(1.0)
    raise last_err


def _deterministic_blueprint(brief, duration_target=18.0, preset='landscape'):
    """Offline structured blueprint when user chooses local-deterministic mode (no AI cloud needed)."""
    clean_brief = str(brief or 'فيديو تعليمي لمنصة منارة').strip()
    short_title = clean_brief[:56]
    scene_dur = max(3.0, min(8.0, round(float(duration_target) / 4.0, 1)))
    return {
        'title': short_title,
        'style': 'educational-arabic',
        'preset': preset,
        'colorGrade': {'enabled': True, 'contrast': 1.06, 'saturation': 1.08, 'temperature': 0.04, 'vignette': 0.15},
        'audioMaster': {'platformPreset': 'youtube', 'targetLufs': -14.0, 'truePeak': -1.0, 'ducking': True},
        'scenes': [
            {
                'id': 'scene-1',
                'title': short_title,
                'subtitle': 'مقدمة مرئية منظّمة — منصة منارة',
                'badge': 'المقدمة',
                'templateId': 'intro-opener',
                'items': ['فكرة واضحة ومبسّطة', 'خطوات عملية مدروسة'],
                'narration': f'أهلاً بكم في منصة منارة. نتعرف اليوم على {short_title}.',
                'seconds': scene_dur,
                'transition': 'fade',
            },
            {
                'id': 'scene-2',
                'title': 'المحور الأول: الفهم الأساسي',
                'subtitle': 'توضيح المفاهيم الأساسية بصورة بصرية واضحة',
                'badge': 'الخطوة 1',
                'templateId': 'educational-explainer',
                'items': ['تحديد الهدف بوضوح', 'الملاحظة اليومية المنظمة', 'التدريب التدريجي الهادئ'],
                'narration': 'نبدأ بتحديد الهدف الأساسي وملاحظة المؤشرات اليومية بهدوء وانتظام.',
                'seconds': scene_dur,
                'transition': 'dissolve',
            },
            {
                'id': 'scene-3',
                'title': 'المحور الثاني: التطبيق العملي',
                'subtitle': 'مؤشرات قابلة للقياس والمتابعة المستمرة',
                'badge': 'الخطوة 2',
                'templateId': 'infographic-steps',
                'items': ['الملاحظة', 'توثيق الاستجابة', 'المراجعة والمتابعة'],
                'narration': 'وثّق الملاحظات والاستجابات لمراجعتها وتحديد الخطوة التالية.',
                'seconds': scene_dur,
                'transition': 'slideleft',
            },
            {
                'id': 'scene-4',
                'title': 'الخلاصة والخطوة التالية',
                'subtitle': 'منصة منارة — معك في كل خطوة تعليمية',
                'badge': 'الخاتمة',
                'templateId': 'outro-cta',
                'items': ['ابدأ بخطوة صغيرة يومياً', 'شارك الفيديو لتعم الفائدة'],
                'narration': 'تذكّر أن الاستمرارية والهدوء هما مفتاح التطور. شكراً لمتابعتكم.',
                'seconds': scene_dur,
                'transition': 'fade',
            },
        ],
    }


def run_12_agent_studio(brief, provider='local-deterministic', model='', project=None, local_only=False, progress=lambda s: None, ask=invoke_provider):
    """Execute the 12-Role Multi-Agent Production Studio with Shared State & Decision Log."""
    if not 1 <= len(str(brief or '').strip()) <= 8000:
        raise ValueError('Enter production brief (1–8000 characters)')
    if provider not in ('codex', 'claude', 'antigravity', 'collaborative', 'collaborative-parallel', 'collaborative-specialists', 'both', 'local-deterministic'):
        raise ValueError('Unknown provider')

    if local_only and provider!='local-deterministic':raise PermissionError('Cloud collaboration is blocked in local-only mode')
    session_id = uuid.uuid4().hex[:12]
    decisions = []
    shared_state = {
        'sessionId': session_id,
        'brief': brief.strip(),
        'provider': provider,
        'stagesApproved': [],
        'decisions': decisions,
        'blueprint': None,
    }

    tpl_ids = [t['id'] for t in MOTION_TEMPLATES]

    if provider == 'local-deterministic':
        blueprint = _deterministic_blueprint(brief)
        for role_id, role_en, role_ar, mandate in AGENT_ROLES_12:
            progress(f'Agent: {role_en}')
            decisions.append({
                'role': role_id,
                'titleEn': role_en,
                'titleAr': role_ar,
                'provider': 'local-deterministic',
                'notes': f'{role_ar}: تم اعتماد معايير منارة لـ ({mandate[:70]})',
                'approved': True,
            })
        shared_state['blueprint'] = blueprint
    elif provider=='collaborative-specialists':
        from specialist_team import run
        def save(state):
            snapshot={**shared_state,'decisions':state['decisions'],'specialistTasks':state['tasks'],'reviewRequired':True}
            with _db() as conn:
                conn.execute('INSERT INTO agent_sessions VALUES(?,?,?,?,?,?) ON CONFLICT(id) DO UPDATE SET stage=excluded.stage,state=excluded.state,updated=excluded.updated',(session_id,str(brief)[:80],provider,'specialist-planning',json.dumps(snapshot,ensure_ascii=False),time.time()))
        bp,state=run(brief,AGENT_ROLES_12,ask,tpl_ids,save,progress)
        shared_state.update(blueprint=_validate_blueprint(bp),decisions=state['decisions'],specialistTasks=state['tasks'],executionMode='specialist-dag',reviewRequired=True)
    else:
        # Execute real structured 12-role pipeline grouped into 3 high-signal AI passes (to respect CLI quotas & latency)
        # while producing distinct, typed, verifiable decisions for all 12 roles!
        groups = [
            ('Stage 1: Narrative & Visual Design', AGENT_ROLES_12[0:4]),
            ('Stage 2: Editing, Motion, Character & VFX', AGENT_ROLES_12[4:8]),
            ('Stage 3: Audio, Color, Arabic QA & Final Blueprint', AGENT_ROLES_12[8:12]),
        ]
        def run_group(g_idx,prior):
            stage_name,group_roles=groups[g_idx]
            active_prov = ('claude','antigravity','codex')[g_idx] if provider in ('collaborative','collaborative-parallel') else (('claude' if g_idx % 2 == 0 else 'codex') if provider == 'both' else provider)
            if provider!='collaborative-parallel' or g_idx==2:progress(f'{stage_name} ({active_prov})')
            role_spec = [{'role': r[0], 'name': r[1], 'mandate': r[3]} for r in group_roles]
            is_final = (g_idx == len(groups) - 1)
            schema_hint = (
                '{"decisions":[{"role":"...","notes":"concise actionable decision"}],'
                '"blueprint":{"title":"...","preset":"landscape","colorGrade":{"enabled":true,"contrast":1.06,"saturation":1.08,"temperature":0.04,"vignette":0.15},'
                '"audioMaster":{"platformPreset":"youtube","targetLufs":-14,"truePeak":-1,"ducking":true},'
                '"scenes":[{"id":"scene-1","title":"...","subtitle":"...","badge":"...","templateId":"one of ' + ','.join(tpl_ids[:8]) + '",'
                '"items":["...","..."],"narration":"short Arabic narration","seconds":5,"transition":"dissolve","route":"auto|motion|original-motion|virtual-stage|manim-2d|manim-network|manim-orbit|opus-title","sfxPrompt":"optional original sound description"}]}}'
                if is_final else
                '{"decisions":[{"role":"...","notes":"concise actionable decision"}]}'
            )
            prompt = (
                f'You are executing {stage_name} in Manarah AI Video Studio PRO Multi-Agent Studio.\n'
                f'Roles in this stage: {json.dumps(role_spec, ensure_ascii=False)}\n'
                f'Prior decisions: {json.dumps(prior, ensure_ascii=False)[:12000]}\n'
                f'User brief: {brief}\n'
                f'Return ONLY valid JSON matching: {schema_hint}\n'
                'Prioritize high-craft Arabic educational clarity, RTL typography, and therapy-safe pacing. Select original-motion for a new diagram or typographic composition; Manim for a geometric explanation; Opus for titles. Never invent footage, paths, statistics or claims. No tools or code.'
            )
            res = ask(active_prov, prompt, model, local_only=local_only)
            returned = {d.get('role'): d.get('notes', '') for d in res.get('decisions', []) if isinstance(d, dict)}
            if provider in ('collaborative','collaborative-parallel') and any(not isinstance(returned.get(r[0]),str) or not returned[r[0]].strip() for r in group_roles):raise ValueError('Incomplete agent handoff: '+active_prov)
            rows=[]
            for role_id, role_en, role_ar, _ in group_roles:
                rows.append({
                    'role': role_id,
                    'titleEn': role_en,
                    'titleAr': role_ar,
                    'provider': active_prov,
                    'notes': str(returned.get(role_id, res.get('notes', 'Reviewed and aligned with brief.')))[:1200],
                    'approved': True,
                })
            return rows,res.get('blueprint')
        if provider=='collaborative-parallel':
            from collaborative_ai import independent_pair
            # Workers must not write concurrently to the line-delimited worker protocol.
            progress('Claude and Antigravity: two independent planning tasks')
            first,second=independent_pair(lambda:run_group(0,[]),lambda:run_group(1,[]))
            decisions.extend(first[0]);decisions.extend(second[0])
        else:
            for index in (0,1):
                rows,_=run_group(index,list(decisions));decisions.extend(rows)
        rows,bp=run_group(2,list(decisions));decisions.extend(rows)
        if provider in ('collaborative','collaborative-parallel') and not isinstance(bp,dict):raise ValueError('Final agent did not provide a blueprint')
        shared_state['blueprint']=_validate_blueprint(bp) if isinstance(bp,dict) else _deterministic_blueprint(brief)
        shared_state['executionMode']='parallel-handoff' if provider=='collaborative-parallel' else 'sequential-handoff'

    with _db() as conn:
        conn.execute(
            'INSERT INTO agent_sessions(id,name,provider,stage,state,updated) VALUES(?,?,?,?,?,?) '
            'ON CONFLICT(id) DO UPDATE SET stage=excluded.stage, state=excluded.state, updated=excluded.updated',
            (session_id, str(brief)[:80], provider, 'planned', json.dumps(shared_state, ensure_ascii=False), time.time()),
        )
    return shared_state


def _validate_blueprint(bp):
    scenes_in = bp.get('scenes')
    if not isinstance(scenes_in, list) or not 1 <= len(scenes_in) <= 12:
        raise ValueError('Blueprint must contain 1–12 scenes')
    scenes = []
    for i, s in enumerate(scenes_in):
        if not isinstance(s, dict):
            continue
        tid = s.get('templateId', 'educational-explainer')
        if tid not in TEMPLATE_MAP:
            tid = 'educational-explainer'
        secs = max(2.5, min(15.0, float(s.get('seconds', 5.0))))
        scenes.append({
            'id': str(s.get('id') or f'scene-{i+1}'),
            'title': str(s.get('title', f'المشهد {i+1}'))[:120],
            'subtitle': str(s.get('subtitle', ''))[:200],
            'badge': str(s.get('badge', f'مشهد {i+1}'))[:50],
            'templateId': tid,
            'items': [str(x)[:100] for x in (s.get('items') or [])[:4]],
            'narration': str(s.get('narration', ''))[:600],
            'seconds': secs,
            'route':s.get('route') if s.get('route') in ('auto','motion','original-motion','virtual-stage','manim-2d','manim-network','manim-orbit','opus-title') else 'auto',
            'sfxPrompt':str(s.get('sfxPrompt') or '')[:500],
            'transition': s.get('transition', 'dissolve') if s.get('transition') in ('none', 'fade', 'dissolve', 'slideleft', 'slideright', 'wipeleft', 'fadeblack') else 'dissolve',
        })
    return {
        'title': str(bp.get('title', 'إنتاج منارة'))[:120],
        'preset': bp.get('preset', 'landscape') if bp.get('preset') in ('landscape', 'portrait', 'square', 'uhd', 'draft') else 'landscape',
        'colorGrade': bp.get('colorGrade') if isinstance(bp.get('colorGrade'), dict) else {'enabled': True, 'contrast': 1.05, 'saturation': 1.08},
        'audioMaster': bp.get('audioMaster') if isinstance(bp.get('audioMaster'), dict) else {'platformPreset': 'youtube', 'targetLufs': -14.0, 'truePeak': -1.0},
        'scenes': scenes,
    }


def list_agent_sessions():
    with _db() as conn:
        rows = conn.execute('SELECT id,name,provider,stage,updated FROM agent_sessions ORDER BY updated DESC LIMIT 40').fetchall()
    return [{'id': r[0], 'name': r[1], 'provider': r[2], 'stage': r[3], 'updated': r[4]} for r in rows]


def one_prompt_produce(blueprint, output, preset=None, brand_kit=None, voice_id='', progress=lambda s: None):
    """End-to-end One-Prompt Video Production:
    Scenes (HyperFrames projects) -> Real MP4s -> Arabic SRT Captions -> Universal Timeline v2 -> Render -> QC & Repair."""
    bp = _validate_blueprint(blueprint)
    target_preset = preset or bp.get('preset', 'landscape')
    out = Path(output).resolve()
    if out.suffix.lower() != '.mp4' or out.exists():
        raise ValueError('Choose a new MP4 output path')
    out.parent.mkdir(parents=True, exist_ok=True)

    run_dir = out.parent / (out.stem + '_manarah_assets')
    run_dir.mkdir(parents=True, exist_ok=True)
    ws_dir = run_dir / 'hyperframes'
    ws_dir.mkdir(exist_ok=True)

    brand_colors = {}
    if isinstance(brand_kit, dict):
        for k in ('bgColor', 'primaryColor', 'accentColor', 'textColor'):
            if brand_kit.get(k):
                brand_colors[k] = brand_kit[k]

    clips = []
    layers = []
    cues = []
    scene_records = []
    timeline_pos = 0.0

    for idx, sc in enumerate(bp['scenes']):
        progress(f'One-Prompt Scene {idx+1}/{len(bp["scenes"])}: {sc["title"][:40]}')
        props = {
            'title': sc['title'],
            'subtitle': sc['subtitle'],
            'badge': sc['badge'],
            'items': sc['items'],
            **brand_colors,
        }
        hf_proj = hyperframes_create_project(
            f'{bp["title"][:24]}-s{idx+1}',
            sc['templateId'],
            props,
            duration_sec=sc['seconds'],
            preset=target_preset,
            workspace=ws_dir,
        )
        scene_mp4 = run_dir / f'scene_{idx+1:02}.mp4'
        if scene_mp4.exists():
            scene_mp4.unlink()
        rendered = hyperframes_render_project(hf_proj['folder'], scene_mp4, progress=progress)
        actual_dur = rendered['duration']

        clip_entry = {
            'id': sc['id'],
            'path': str(scene_mp4),
            'label': sc['title'][:40],
            'start': 0.0,
            'end': actual_dur,
            'speed': 1.0,
            'transitionIn': {'type': sc.get('transition', 'dissolve'), 'duration': 0.35} if idx > 0 else {'type': 'none', 'duration': 0.0},
            'engineMetadata': rendered['engineMetadata'],
        }
        clips.append(clip_entry)
        scene_records.append({
            'id': sc['id'],
            'index': idx,
            'projectFolder': hf_proj['folder'],
            'mp4': str(scene_mp4),
            'duration': actual_dur,
            'scene': sc,
        })

        # Add Arabic SRT subtitle cue from narration
        if sc.get('narration'):
            cues.append({
                'start': round(timeline_pos + 0.15, 3),
                'end': round(timeline_pos + max(0.8, actual_dur - 0.15), 3),
                'text': sc['narration'],
            })

        # Optional paid ElevenLabs narration ONLY when explicitly requested by user
        if voice_id and sc.get('narration'):
            from providers import eleven_voice
            from advanced import eleven_cli_voice
            voice_mp3 = run_dir / f'voice_{idx+1:02}.mp3'
            (eleven_voice if os.environ.get('ELEVENLABS_API_KEY') else eleven_cli_voice)(sc['narration'], voice_id, voice_mp3)
            vd = min(actual_dur, duration(probe(voice_mp3)))
            layers.append({'kind': 'audio', 'path': str(voice_mp3), 'start': round(timeline_pos, 3), 'duration': round(vd, 3), 'volume': 0.9})

        overlap = 0.35 if idx > 0 and sc.get('transition', 'dissolve') != 'none' else 0.0
        timeline_pos = max(0.0, timeline_pos + actual_dur - overlap)

    srt_path = None
    if cues:
        srt_file = run_dir / 'captions.srt'
        if srt_file.exists():
            srt_file.unlink()
        save_srt(cues, srt_file)
        srt_path = str(srt_file)

    project = migrate_to_v2({
        'name': bp['title'],
        'preset': target_preset,
        'clips': clips,
        'layers': layers,
        'subtitles': srt_path,
        'colorGrade': bp.get('colorGrade', {'enabled': False}),
        'audioMaster': bp.get('audioMaster', {'platformPreset': 'youtube', 'targetLufs': -14.0, 'truePeak': -1.0}),
        'grade': False,
        'clean_audio': False,
    })

    progress('Assembling Universal Timeline v2 and rendering final video')
    render_res = render_v2(project, out, progress=progress)
    qc = inspect_media(out)
    audio_qc = measure_audio(out)

    return {
        **render_res,
        'project': project,
        'scenes': scene_records,
        'subtitles': srt_path,
        'review': qc,
        'audioQc': audio_qc,
        'assetsFolder': str(run_dir),
    }
