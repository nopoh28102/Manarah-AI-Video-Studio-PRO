import { app, BrowserWindow, dialog, ipcMain, protocol, shell, safeStorage, Menu } from 'electron';
import { spawn, execFile, spawnSync } from 'node:child_process';
import { randomUUID, createHash } from 'node:crypto';
import { readFile, writeFile, mkdir, stat, readdir, unlink } from 'node:fs/promises';
import { readFileSync, writeFileSync, renameSync, mkdirSync, unlinkSync, existsSync } from 'node:fs';
import path from 'node:path';
import { localMediaResponse } from './local-media.mjs';
import { renderHtmlSceneOffscreen } from './motion-renderer';

protocol.registerSchemesAsPrivileged([
  { scheme: 'studio-media', privileges: { standard: true, secure: true, supportFetchAPI: true, stream: true } },
]);

let win: BrowserWindow | null = null;
let active: { id: string; p: any; op: string } | null = null;

type JobRecord = { id: string; op: string; state: string; started: number; ended?: number };
let jobs: JobRecord[] = [];
let voiceKey = '';

const storage = (name: string) => path.join(app.getPath('userData'), name);

function persistJobs() {
  try {
    const f = storage('jobs.json');
    writeFileSync(f + '.tmp', JSON.stringify(jobs.slice(-200)));
    renameSync(f + '.tmp', f);
  } catch (e) {
    console.error('Job history write failed', e);
  }
}

function finish(id: string, state: string) {
  const j = jobs.find((x) => x.id === id);
  if (j && j.state === 'running') {
    j.state = state;
    j.ended = Date.now();
    persistJobs();
  }
  win?.webContents.send('job:history', jobs);
}

function loadLocalState() {
  mkdirSync(app.getPath('userData'), { recursive: true });
  try {
    jobs = JSON.parse(readFileSync(storage('jobs.json'), 'utf8'));
    if (!Array.isArray(jobs)) jobs = [];
    for (const j of jobs) {
      if (j.state === 'running') {
        j.state = 'interrupted';
        j.ended = Date.now();
      }
    }
    persistJobs();
  } catch {
    jobs = [];
  }
  try {
    if (safeStorage.isEncryptionAvailable()) {
      voiceKey = safeStorage.decryptString(readFileSync(storage('elevenlabs.enc')));
    }
  } catch {
    voiceKey = '';
  }
}

const media = new Map<string, string>();
const allowed = new Set<string>();

const operations = new Set([
  'probe', 'inventory', 'render', 'render_v2', 'motion', 'analyze', 'plan', 'reference', 'review',
  'effect', 'voice', 'transcribe', 'comfy', 'blender', 'hyperframes', 'remotion', 'openmontage',
  'weftcut', 'mcp_list', 'mcp_call', 'project_save', 'project_list', 'project_load', 'eleven_login', 'agy_login', 'agy_test',
  'neural', 'install', 'preview', 'template', 'batch', 'prepare', 'story_draft', 'story_produce',
  'character_animate', 'character_generate', 'character_profile_save', 'character_profile_list',
  'captions_read', 'captions_save', 'captions_retime', 'captions_project', 'audio_measure',
  'audio_master', 'encoders', 'encode', 'speech_status', 'speech_install', 'shorts_candidates',
  'shorts_export', 'project_manifest_write', 'project_manifest_read', 'project_versions',
  'project_version_load', 'engine_setup', 'semantic_context', 'team_plan', 'quality_repair',
  'mesh_generate', 'mesh_render', 'muse_lipsync', 'production_readiness', 'artistic_review',
  // PRO v2 operations
  'waveform', 'thumbnails', 'proxy_generate', 'otio_export', 'otio_import',
  'project_missing_media', 'project_relink',
  'motion_templates', 'hf_create', 'hf_list', 'hf_load', 'hf_update', 'hf_render', 'hf_ai_generate',
  'remotion_inspect', 'remotion_props_render',
  'provider_caps', 'agents_12_run', 'agents_sessions', 'one_prompt_produce',
  'semantic_pro', 'style_analyze', 'conversational_reference', 'conversational_clarify', 'conversational_compare', 'style_list', 'brand_kit_list', 'brand_kit_save', 'shorts_export_pro',
  'hardware_profile', 'engine_manager', 'engine_custom_path', 'vmaf_measure',
  'audio_master_pro', 'self_improve_quality', 'vfx_pro',
  'character_pro_save', 'character_pro_list', 'character_animate_pro',
  // Viral Reels Engine, SFX Library, 99Sounds Packs, Opus Motion Library & Auto Sound Design
  'sfx_catalog', 'sfx_pack_register', 'sfx_pack_list', 'sfx_browse', 'auto_sfx',
  'viral_catalog', 'viral_scene_html', 'viral_reel_assemble',
  'eleven_voice_library', 'eleven_voice_design', 'eleven_voice_save',
  'render_cache_status',
  'original_motion_starter', 'original_motion_plan', 'original_motion_render',
  'production_runs', 'production_recover', 'production_finalize', 'ai_connection_doctor', 'design_cache_status',
  'creative_index', 'creative_index_clear', 'creative_search', 'creative_plan', 'creative_preview', 'creative_apply', 'creative_preferences',
  'light_track', 'light_matte', 'pipeline_preflight', 'performance_status', 'virtual_stage_preview', 'director_art_direction', 'director_plan_raw', 'director_plan_idea', 'director_blueprint', 'director_execute', 'director_stock_candidates',
  'commercial_stock_status', 'commercial_stock_search', 'commercial_stock_import', 'manim_status', 'manim_render', 'scientific_review', 'scientific_review_batch',
  'visual_plan', 'visual_render', 'visual_stock_search', 'visual_stock_import',
  'opus_status', 'opus_catalog', 'opus_suggest', 'opus_render', 'opus_recipe_render',
]);

const mediaKeys = [
  'path', 'source', 'output', 'workflow', 'folder', 'executable',
  'music', 'subtitles', 'reference', 'expression', 'audio', 'modelPath', 'distorted', 'lutPath', 'glbPath', 'blinkImage',
];

function pathKey(p: string) {
  const absolute = path.resolve(p);
  return process.platform === 'win32' ? absolute.toLowerCase() : absolute;
}

function isManagedMotionPath(p: string) {
  const key = pathKey(p);
  const managedRoot = pathKey(path.join(app.getPath('userData'), 'motion-projects'));
  const proxiesRoot = pathKey(path.join(app.getPath('userData'), 'proxies'));
  return key.startsWith(managedRoot + path.sep) || key === managedRoot || key.startsWith(proxiesRoot + path.sep);
}

function authorized(p: string) {
  const key = pathKey(p);
  if (isManagedMotionPath(p)) return true;
  return [...allowed].some((v) => pathKey(v) === key);
}

function register(p: string) {
  const absolute = path.resolve(p);
  allowed.add(absolute);
  const id = randomUUID();
  media.set(id, absolute);
  return { path: absolute, name: path.basename(absolute), url: 'studio-media://asset/' + id };
}

function verify(v: any, depth = 0) {
  if (depth > 16) throw Error('Request nesting too deep');
  if (!v || typeof v !== 'object') return;
  if (Array.isArray(v)) {
    for (const x of v) verify(x, depth + 1);
    return;
  }
  for (const [k, x] of Object.entries(v)) {
    if (mediaKeys.includes(k) && typeof x === 'string' && x) {
      if (!authorized(x)) throw Error('Select file through the native dialog first: ' + k);
    } else {
      verify(x, depth + 1);
    }
  }
}

let cachedDevPython: { executable: string; prefixArgs: string[] } | null = null;

function resolveDevPython(): { executable: string; prefixArgs: string[] } {
  if (cachedDevPython) return cachedDevPython;
  if (process.platform === 'win32') {
    for (const ver of ['-3.12', '-3.13', '-3.11', '-3.14']) {
      const probe = spawnSync('py', [ver, '-c', 'import sys; assert sys.version_info>=(3,10)'], { windowsHide: true });
      if (probe.status === 0) {
        cachedDevPython = { executable: 'py', prefixArgs: [ver] };
        return cachedDevPython;
      }
    }
    cachedDevPython = { executable: 'python', prefixArgs: [] };
    return cachedDevPython;
  }
  cachedDevPython = { executable: 'python3', prefixArgs: [] };
  return cachedDevPython;
}

function worker(op: string, data: any) {
  if (active) throw Error('Another operation is running');
  if (!operations.has(op)) throw Error('Unknown operation: ' + op);
  verify(data);
  if(op==='conversational_compare'){
    for(const file of [data?.before,data?.after]) if(typeof file!=='string'||!authorized(file)||!existsSync(file)) throw Error('Select or render both authorized candidate videos first');
  }
  const id = randomUUID();
  const dev = !app.isPackaged;
  const root = dev ? path.join(app.getAppPath(), 'backend') : path.join(process.resourcesPath, 'backend');
  let executable: string;
  let args: string[];
  if (dev) {
    const py = resolveDevPython();
    executable = py.executable;
    args = [...py.prefixArgs, path.join(root, 'worker.py')];
  } else {
    executable = path.join(root, process.platform === 'win32' ? 'worker.exe' : 'worker');
    args = [];
  }

  return new Promise((resolve, reject) => {
    const p = spawn(executable, args, {
      cwd: app.getPath('userData'),
      windowsHide: true,
      stdio: ['pipe', 'pipe', 'pipe'],
      env: {
        ...Object.fromEntries(Object.entries(process.env).filter(([k]) => !['PIXABAY_API_KEY','PEXELS_API_KEY'].includes(k.toUpperCase()) || (op.startsWith('commercial_stock_') || op === 'director_execute' || op === 'director_stock_candidates'))),
        PATH: [
          ...(app.isPackaged ? [path.join(root, 'ffmpeg')] : []),
          ...(process.platform === 'win32' && process.env.APPDATA ? [path.join(process.env.APPDATA, 'npm')] : []),
          ...(process.platform === 'win32' ? [path.join(process.env.USERPROFILE || '', '.local', 'bin')] : []),
          process.env.PATH || '',
        ].filter(Boolean).join(path.delimiter),
        ...(voiceKey && ['voice', 'story_produce', 'one_prompt_produce', 'director_execute', 'eleven_voice_library', 'eleven_voice_design', 'eleven_voice_save'].includes(op) ? { ELEVENLABS_API_KEY: voiceKey } : {}),
        MANARAH_ENGINE_SETUP: app.isPackaged
          ? path.join(root, 'setup-engines.ps1')
          : path.join(app.getAppPath(), 'build', 'setup-engines.ps1'),
        MANARAH_STT_RUNNER: path.join(root, 'stt_runner.py'),
        MANARAH_ASSETS: app.isPackaged ? path.join(process.resourcesPath, 'assets') : path.join(app.getAppPath(), 'assets'),
        PYTHONUTF8: '1',
        MANARAH_DB: path.join(app.getPath('userData'), 'projects.sqlite'),
      },
    });
    active = { id, p, op };
    jobs.push({ id, op, state: 'running', started: Date.now() });
    jobs = jobs.slice(-200);
    persistJobs();
    win?.webContents.send('job:history', jobs);

    let stdout = '';
    let stderr = '';
    let pending = '';
    let stopped = false;
    p.stdout.setEncoding('utf8');
    p.stderr.setEncoding('utf8');
    const emit = (text: string) => win?.webContents.send('job:progress', { id, op, text });

    p.stdout.on('data', (b) => {
      stdout += b.toString();
      if (stdout.length > 16_000_000) {
        stopped = true;
        p.kill();
      }
    });
    p.stderr.on('data', (b) => {
      const s = b.toString();
      stderr = (stderr + s).slice(-6000);
      pending += s;
      let i: number;
      while ((i = pending.indexOf('\n')) >= 0) {
        emit(pending.slice(0, i));
        pending = pending.slice(i + 1);
      }
      if (pending.length > 4000) {
        emit(pending);
        pending = '';
      }
    });

    p.on('error', (e) => {
      active = null;
      finish(id, 'failed');
      reject(e);
    });
    p.on('close', (code) => {
      active = null;
      if (stopped || code !== 0) {
        finish(id, 'failed');
        reject(Error(stderr || 'Worker stopped (' + code + ')'));
        return;
      }
      try {
        const r = JSON.parse(stdout);
        if (!r.ok) throw Error(r.error);
        const value = r.value;
        if (value?.output && typeof value.output === 'string') {
          const requested = typeof data?.output === 'string' ? data.output : null;
          if (requested && authorized(requested) && existsSync(requested)) {
            value.output = requested;
            value.media = register(requested);
          } else if (authorized(value.output) && existsSync(value.output)) {
            value.media = register(value.output);
          }
        }
        if (['visual_render', 'visual_stock_import', 'commercial_stock_import', 'manim_render'].includes(op) && Array.isArray(value?.scenes)) {
          for (const scene of value.scenes) {
            if (!scene.output || !isManagedMotionPath(scene.output) || !existsSync(scene.output)) throw Error('Invalid managed visual output');
            scene.media = register(scene.output);
          }
        }
        if (op === 'light_matte' && value?.matte && isManagedMotionPath(value.matte) && existsSync(value.matte)) value.matteMedia=register(value.matte);
        if (op === 'creative_preview' && Array.isArray(value?.candidates)) {
          for (const c of value.candidates) {
            if (!c.output || !isManagedMotionPath(c.output) || !existsSync(c.output)) throw Error('Invalid preview output');
            c.media=register(c.output);
          }
        }
        if (op === 'eleven_voice_design' && Array.isArray(value?.previews)) {
          for (const v of value.previews) {
            if (!v.output || !isManagedMotionPath(v.output) || !existsSync(v.output)) throw Error('Invalid managed audio preview');
            v.media = register(v.output);
          }
        }
        if (op === 'director_execute' && Array.isArray(value?.creativeQuality?.scenes)) {
          for (const row of value.creativeQuality.scenes) {
            for (const key of ['before','after']) {
              const f=row[key];
              if(f && isManagedMotionPath(f) && existsSync(f)) row[key+'Media']=register(f);
            }
          }
        }
        if (['director_execute','production_finalize'].includes(op) && value?.project) {
          const pr = value.project;
          const paths = [...(pr.clips||[]).map((c:any)=>c.path), ...(pr.layers||[]).map((l:any)=>l.path), pr.music, pr.subtitles].filter(Boolean);
          value.directorMedia = [];
          for (const f of new Set<string>(paths)) {
            if (!authorized(f) || !existsSync(f)) throw Error('Unapproved director asset');
            value.directorMedia.push(register(f));
          }
        }
        // Register generated scene assets for one_prompt_produce so timeline can play them immediately
        if (op === 'one_prompt_produce' && Array.isArray(value?.scenes)) {
          value.sceneMedia = [];
          for (const sc of value.scenes) {
            if (sc?.mp4 && existsSync(sc.mp4)) {
              value.sceneMedia.push(register(sc.mp4));
            }
          }
          if (value.subtitles && existsSync(value.subtitles)) {
            allowed.add(path.resolve(value.subtitles));
          }
        }
        finish(id, 'completed');
        resolve(value);
      } catch (e) {
        finish(id, 'failed');
        reject(e);
      }
    });
    p.stdin.on('error', () => {});
    p.stdin.end(JSON.stringify({ op, data }));
    emit('Started ' + op);
  });
}

async function cancel() {
  if (!active) return false;
  finish(active.id, 'cancelled');
  const p = active.p;
  if (process.platform === 'win32' && p.pid) {
    await new Promise<void>((r) => execFile('taskkill', ['/pid', String(p.pid), '/T', '/F'], () => r()));
  } else {
    p.kill('SIGTERM');
  }
  return true;
}

async function cachedPreview(project: any) {
  if (active) throw Error('Another operation is running');
  verify(project);
  if (!Array.isArray(project?.clips) || !project.clips.length) throw Error('Import video first');
  const paths = [
    ...project.clips.map((c: any) => c.path),
    ...(project.layers || []).map((l: any) => l.path),
    project.music,
    project.subtitles,
  ].filter(Boolean);
  const fingerprints = [];
  for (const p of [...new Set<string>(paths)]) {
    const s = await stat(p);
    fingerprints.push([p, s.size, s.mtimeMs]);
  }
  const id = createHash('sha256').update(JSON.stringify([app.getVersion(), project, fingerprints])).digest('hex');
  const dir = path.join(app.getPath('userData'), 'previews');
  await mkdir(dir, { recursive: true });
  const output = path.join(dir, id + '.mp4');
  allowed.add(output);
  try {
    const s = await stat(output);
    if (s.size > 0) {
      const checked: any = await worker('probe', { path: output });
      if (checked?.duration > 0) return { output, duration: checked.duration, media: register(output), cached: true };
    }
    await unlink(output);
  } catch (e: any) {
    if (e?.code !== 'ENOENT') {
      try {
        await unlink(output);
      } catch {}
    }
  }
  const result = await worker('preview', { project, output });
  const entries = await readdir(dir, { withFileTypes: true });
  const old = [];
  for (const e of entries) {
    if (e.isFile() && /^[a-f0-9]{64}\.mp4$/.test(e.name) && e.name !== path.basename(output)) {
      const file = path.join(dir, e.name);
      try {
        const s = await stat(file);
        old.push({ file, size: s.size, mtime: s.mtimeMs });
      } catch {}
    }
  }
  old.sort((a, b) => b.mtime - a.mtime);
  let bytes = 0;
  for (let i = 0; i < old.length; i++) {
    bytes += old[i].size;
    if (i >= 8 || bytes > 512 * 1024 * 1024) {
      try {
        await unlink(old[i].file);
      } catch {}
    }
  }
  return result;
}

async function generateManagedProxy(sourcePath: string, encoder = 'libx264') {
  if (!authorized(sourcePath)) throw Error('Source media not authorized');
  const s = await stat(sourcePath);
  const hash = createHash('sha256').update(`${sourcePath}:${s.size}:${s.mtimeMs}`).digest('hex').slice(0, 20);
  const dir = path.join(app.getPath('userData'), 'proxies');
  await mkdir(dir, { recursive: true });
  const output = path.join(dir, `proxy_${hash}.mp4`);
  allowed.add(output);
  if (existsSync(output)) {
    return { output, media: register(output), cached: true };
  }
  return worker('proxy_generate', { source: sourcePath, output, height: 360, encoder });
}

async function handleRenderViralScene(data: any) {
  const output = String(data?.output || '');
  if (!output || !authorized(output)) throw Error('Select output path through native dialog first');
  const width = Number(data?.width) || 1080;
  const height = Number(data?.height) || 1920;
  const fps = Number(data?.fps) || 30;
  const duration = Number(data?.duration) || 4;
  const emit = (text: string) => win?.webContents.send('job:progress', { id: 'viral', op: 'render_viral_scene', text });
  let html = typeof data?.html === 'string' && data.html.trim() ? data.html : '';
  if (!html) {
    const built: any = await worker('viral_scene_html', {
      templateId: data?.templateId || 'reels-hook-punch',
      props: data?.props || {},
      width,
      height,
      duration,
    });
    html = built.html;
  }
  emit('Launching Sandboxed Chromium GSAP Offscreen Renderer...');
  const res = await renderHtmlSceneOffscreen({ html, width, height, fps, duration, outputPath: output, onProgress: emit });
  return { ...res, renderer: 'electron-chromium-gsap-offscreen', media: register(output) };
}

async function handleProduceViralReel(data: any) {
  const output = String(data?.output || '');
  if (!output || !authorized(output)) throw Error('Select output path through native dialog first');
  const scenes = Array.isArray(data?.scenes) && data.scenes.length ? data.scenes : [];
  if (!scenes.length) throw Error('Provide at least one Reels scene');
  const width = Number(data?.width) || 1080;
  const height = Number(data?.height) || 1920;
  const fps = Number(data?.fps) || 30;
  const emit = (text: string) => win?.webContents.send('job:progress', { id: 'viral-reel', op: 'produce_viral_reel', text });

  const stageDir = path.join(app.getPath('userData'), 'viral-stage-' + Date.now());
  await mkdir(stageDir, { recursive: true });
  const renderedPaths: string[] = [];

  for (let i = 0; i < scenes.length; i++) {
    const sc = scenes[i];
    const dur = Number(sc.duration) || 3.5;
    emit(`Scene ${i + 1}/${scenes.length}: Generating GSAP + Cairo Arabic Motion Scene`);
    const built: any = await worker('viral_scene_html', {
      templateId: sc.templateId || 'reels-hook-punch',
      props: sc.props || {},
      width,
      height,
      duration: dur,
    });
    const sceneOut = path.join(stageDir, `scene_${i + 1}.mp4`);
    allowed.add(sceneOut);
    await renderHtmlSceneOffscreen({
      html: built.html,
      width,
      height,
      fps,
      duration: dur,
      outputPath: sceneOut,
      onProgress: (m) => emit(`Scene ${i + 1}/${scenes.length} — ${m}`),
    });
    renderedPaths.push(sceneOut);
  }

  emit('Assembling Viral Transitions, Word-by-Word Arabic Captions & Auto Sound Design SFX...');
  const assembled: any = await worker('viral_reel_assemble', {
    scenes: renderedPaths,
    output,
    captions: data?.captions || [],
    captionStyle: data?.captionStyle || 'hormozi-gold',
    transitions: data?.transitions || ['zoom_punch', 'whip_pan_left', 'rgb_glitch', 'flash_burn'],
    musicBed: data?.musicBed ?? 'ambient_reels_beat',
    musicVolume: data?.musicVolume ?? 0.14,
    autoSfx: data?.autoSfx !== false,
    filmGrain: data?.filmGrain !== false,
    width,
    height,
    fps,
  });
  return { ...assembled, renderer: 'electron-chromium-gsap-viral-reels', media: register(output) };
}

function setup() {
  ipcMain.handle('mcp-config', () => {
    const root=app.isPackaged?path.join(process.resourcesPath,'backend'):path.join(app.getAppPath(),'backend');
    const py=app.isPackaged?null:resolveDevPython();
    const command=py?py.executable:path.join(root,process.platform==='win32'?'worker.exe':'worker');
    const args=py?[...py.prefixArgs,path.join(root,'worker.py'),'--mcp']:['--mcp'];
    return {mcpServers:{manarah:{command,args,env:{MANARAH_DB:path.join(app.getPath('userData'),'projects.sqlite'),MANARAH_ASSETS:app.isPackaged?path.join(process.resourcesPath,'assets'):path.join(app.getAppPath(),'assets'),PATH:[path.join(root,'ffmpeg'),process.env.PATH||''].join(path.delimiter),PYTHONUTF8:'1',MANARAH_MCP_ALLOW_PAID:'0'}}}};
  });
  protocol.handle('studio-media', (req) => {
    const u = new URL(req.url);
    const f = media.get(u.pathname.slice(1));
    if (!f || u.host !== 'asset') return new Response('Not found', { status: 404 });
    return localMediaResponse(f, req.method, req.headers.get('range'));
  });

  // Custom Electron frameless titlebar controls
  ipcMain.handle('win:minimize', () => win?.minimize());
  ipcMain.handle('win:maximize', () => {
    if (!win) return false;
    if (win.isMaximized()) win.unmaximize();
    else win.maximize();
    return win.isMaximized();
  });
  ipcMain.handle('win:close', () => win?.close());
  ipcMain.handle('win:isMaximized', () => !!win?.isMaximized());

  ipcMain.handle('pick', async (_, kind: string) => {
    if (kind === 'managed-remotion') {
      const folder = path.join(process.env.LOCALAPPDATA || app.getPath('userData'), 'ManarahStudio', 'engines', 'remotion');
      if (!existsSync(path.join(folder, 'node_modules', '@remotion', 'cli', 'package.json'))) {
        throw Error('Install managed Remotion from Engine Manager first');
      }
      return [register(folder)];
    }
    const filterMap: Record<string, Electron.FileFilter[]> = {
      video: [{ name: 'Video', extensions: ['mp4', 'mov', 'webm', 'mkv', 'avi'] }],
      audio: [{ name: 'Audio', extensions: ['mp3', 'wav', 'aac', 'm4a', 'flac', 'ogg'] }],
      image: [{ name: 'Images', extensions: ['png', 'jpg', 'jpeg', 'webp', 'bmp'] }],
      overlay: [{ name: 'Visual Media', extensions: ['png', 'jpg', 'jpeg', 'webp', 'mp4', 'mov', 'webm'] }],
      json: [{ name: 'JSON', extensions: ['json'] }],
      onnx: [{name:'ONNX model',extensions:['onnx']}],
      otio: [{ name: 'OpenTimelineIO', extensions: ['otio'] }],
      lut: [{ name: '3D LUT', extensions: ['cube', '3dl'] }],
      glb: [{ name: '3D Model', extensions: ['glb', 'gltf'] }],
      face: [{ name: 'Face Video or Image', extensions: ['mp4', 'mov', 'webm', 'png', 'jpg', 'jpeg'] }],
      blend: [{ name: 'Blender', extensions: ['blend'] }],
      srt: [{ name: 'Subtitles', extensions: ['srt'] }],
      exe: [{ name: 'Executable', extensions: ['exe'] }],
    };
    const result = await dialog.showOpenDialog(win!, {
      properties: kind === 'folder' ? ['openDirectory'] : kind === 'video' ? ['openFile', 'multiSelections'] : ['openFile'],
      filters: filterMap[kind],
    });
    return result.canceled ? [] : result.filePaths.map(register);
  });

  ipcMain.handle('output', async (_, kind: string) => {
    const ext = ['mp4', 'mp3', 'srt', 'json', 'glb', 'otio'].includes(kind) ? kind : 'mp4';
    const r = await dialog.showSaveDialog(win!, {
      defaultPath: 'manarah-export.' + ext,
      filters: [{ name: ext.toUpperCase(), extensions: [ext] }],
    });
    if (r.canceled || !r.filePath) return null;
    allowed.add(path.resolve(r.filePath));
    return r.filePath;
  });

  ipcMain.handle('run', async (_, op, data) => {
    if (op === 'preview') return cachedPreview(data.project);
    if (op === 'proxy_auto') return generateManagedProxy(data.source, data.encoder || 'libx264');
    if (op === 'render_viral_scene') return handleRenderViralScene(data);
    if (op === 'produce_viral_reel') return handleProduceViralReel(data);
    const result: any = await worker(op, data);
    if (op === 'sfx_browse' && result && Array.isArray(result.items)) {
      result.items = result.items.map((it: any) => (it?.path ? { ...it, url: register(it.path).url } : it));
    }
    return result;
  });

  ipcMain.handle('cancel', () => cancel());
  ipcMain.handle('history', () => jobs);

  ipcMain.handle('autosave', async (_, data: any) => {
    verify(data?.project);
    const raw = JSON.stringify(data);
    if (raw.length > 4_000_000) throw Error('Recovery snapshot too large');
    const f = storage('recovery.json');
    await writeFile(f + '.tmp', raw, 'utf8');
    renameSync(f + '.tmp', f);
    return true;
  });

  ipcMain.handle('recovery', async () => {
    try {
      return JSON.parse(await readFile(storage('recovery.json'), 'utf8'));
    } catch {
      return null;
    }
  });

  ipcMain.handle('clear-recovery', async () => {
    try {
      await unlink(storage('recovery.json'));
    } catch (e: any) {
      if (e.code !== 'ENOENT') throw e;
    }
    return true;
  });

  ipcMain.handle('key-status', () => ({
    configured: !!voiceKey || !!process.env.ELEVENLABS_API_KEY,
    encrypted: safeStorage.isEncryptionAvailable(),
  }));

  ipcMain.handle('set-voice-key', (_, key: string) => {
    if (typeof key !== 'string' || key.length > 500 || /[\r\n]/.test(key)) throw Error('Invalid credential');
    if (
      !safeStorage.isEncryptionAvailable() ||
      (process.platform === 'linux' && safeStorage.getSelectedStorageBackend() === 'basic_text')
    ) {
      throw Error('Secure system key storage unavailable; use official CLI login');
    }
    const f = storage('elevenlabs.enc');
    if (!key.trim()) {
      voiceKey = '';
      try {
        unlinkSync(f);
      } catch {}
      return true;
    }
    writeFileSync(f + '.tmp', safeStorage.encryptString(key.trim()));
    renameSync(f + '.tmp', f);
    voiceKey = key.trim();
    return true;
  });

  ipcMain.handle('reopen-project-media', async (_, paths: unknown) => {
    if (!Array.isArray(paths) || paths.length > 500 || paths.some((x) => typeof x !== 'string')) {
      throw Error('Invalid media list');
    }
    const c = await dialog.showMessageBox(win!, {
      type: 'question',
      buttons: ['Cancel', 'Allow'],
      defaultId: 0,
      cancelId: 0,
      message: 'Allow access to the local media referenced in this saved project?',
      detail: paths.join('\n').slice(0, 3000),
    });
    return c.response === 1 ? paths.map(register) : [];
  });

  ipcMain.handle('reveal', (_, p: string) => {
    if (!authorized(p)) throw Error('File not authorized');
    shell.showItemInFolder(p);
  });

  ipcMain.handle('app-info', () => ({
    version: app.getVersion(),
    platform: process.platform,
    packaged: app.isPackaged,
    userData: app.getPath('userData'),
  }));
}

function create() {
  win = new BrowserWindow({
    width: 1480,
    height: 920,
    minWidth: 1080,
    minHeight: 700,
    frame: false,
    titleBarStyle: 'hidden',
    backgroundColor: '#0b0e14',
    title: 'Manarah AI Video Studio PRO',
    webPreferences: {
      preload: path.join(__dirname, 'preload.cjs'),
      contextIsolation: true,
      nodeIntegration: false,
      sandbox: true,
    },
  });
  win.webContents.setWindowOpenHandler(() => ({ action: 'deny' }));
  win.webContents.on('will-navigate', (e) => e.preventDefault());
  win.on('maximize', () => win?.webContents.send('win:maximized', true));
  win.on('unmaximize', () => win?.webContents.send('win:maximized', false));
  Menu.setApplicationMenu(null);
  win.loadFile(path.join(__dirname, 'index.html'));
  win.on('closed', () => {
    win = null;
  });
}

if (process.argv.includes('--media-smoke-test')) {
  const dir = process.env.MANARAH_SMOKE_USERDATA;
  if (dir && path.isAbsolute(dir)) app.setPath('userData', dir);
}

async function mediaSmoke(w: BrowserWindow) {
  const source = process.env.MANARAH_SMOKE_INPUT;
  const output = process.env.MANARAH_SMOKE_OUTPUT;
  if (!source || !output || !path.isAbsolute(source) || !path.isAbsolute(output)) {
    throw Error('Missing fixture paths');
  }
  register(source);
  allowed.add(path.resolve(output));
  const input: any = await worker('probe', { path: source });
  if (input.duration < 1) throw Error('Fixture too short');
  const project = {
    schemaVersion: 2,
    clips: [{ path: source, start: 0, end: 1 }],
    layers: [],
    preset: 'draft',
    title: 'منارة',
    grade: false,
    clean_audio: false,
    music_volume: 0.12,
  };
  const result: any = await worker('render', { project, output });
  if (!result?.review?.decoded || !result.media || Math.abs(result.duration - 1) > 0.3) {
    throw Error('Invalid render result: ' + JSON.stringify({ decoded: result?.review?.decoded, duration: result?.duration }));
  }
  const url = JSON.stringify(result.media.url);
  const playable = await w.webContents.executeJavaScript(
    'new Promise(resolve=>{const v=document.createElement("video");v.muted=true;v.preload="auto";v.style.display="none";document.body.append(v);const done=ok=>{v.remove();resolve(ok)};v.addEventListener("loadeddata",()=>done(v.videoWidth===640&&v.videoHeight===360&&v.duration>.6),{once:true});v.addEventListener("error",()=>done(false),{once:true});setTimeout(()=>done(false),12000);v.src=' +
      url +
      ';v.load();})'
  );
  if (!playable) throw Error('Packaged renderer failed to decode media protocol output');
  console.log('PACKAGED MEDIA SMOKE PASSED');
}

app.whenReady().then(async () => {
  loadLocalState();
  setup();
  if (process.argv.includes('--render-viral-demo')) {
    try {
      const idx = process.argv.indexOf('--render-viral-demo');
      const outPath = path.resolve(process.argv[idx + 1] || 'demos/manarah-viral-reel-gsap-pro.mp4');
      await mkdir(path.dirname(outPath), { recursive: true });
      if (existsSync(outPath)) await unlink(outPath);
      allowed.add(outPath);
      const res = await handleProduceViralReel({
        output: outPath,
        width: 720,
        height: 1280,
        fps: 30,
        captionStyle: 'hormozi-gold',
        transitions: ['zoom_punch', 'whip_pan_left', 'rgb_glitch'],
        musicBed: 'ambient_reels_beat',
        musicVolume: 0.16,
        autoSfx: true,
        filmGrain: true,
        captions: [
          { start: 0.25, end: 2.8, text: '٣ أخطاء يومية تؤخر نطق طفلك' },
          { start: 3.1, end: 5.8, text: 'انزل لمستوى نظره وتكلم ببطء ووضوح' },
          { start: 6.1, end: 8.8, text: '٨٩ بالمائة تحسن ملحوظ خلال ١٢ أسبوعاً' },
        ],
        scenes: [
          { templateId: 'reels-hook-punch', duration: 3.0, props: { badge: 'انتبه لهذه المعلومة!', title: '٣ أخطاء تؤخّر نطق طفلك', subtitle: 'الحل العملي خلال ثوانٍ — منصة منارة', items: ['تجنّب الأسئلة السريعة', 'انتظر ٥ ثوانٍ للاستجابة'] } },
          { templateId: 'reels-split-compare', duration: 3.2, props: { badge: 'الفرق الذهبي', title: 'لا تسأل.. بل علّق!', subtitle: 'أقوى قاعدة في التخاطب الحديث', items: ['❌ ما هذا؟ قل سيارة بسرعة!', '✅ واو! سيارة حمراء سريعة!'] } },
          { templateId: 'reels-big-stat', duration: 3.2, props: { badge: 'نتيجة مثبتة', title: 'تقدّم ملحوظ خلال ١٢ أسبوعاً', subtitle: '١٥ دقيقة يومياً تصنع فرقاً حقيقياً', metric: '89%' } },
        ],
      });
      console.log('VIRAL_DEMO_OK:', JSON.stringify({ output: res.output, width: res.width, height: res.height, duration: res.duration, sfxEvents: res.sfxEvents, decoded: res.review?.decoded }));
      writeFileSync(outPath + '.log', JSON.stringify({ ok: true, output: res.output, width: res.width, height: res.height, duration: res.duration, sfxEvents: res.sfxEvents, decoded: res.review?.decoded }, null, 2));
      app.exit(0);
    } catch (e: any) {
      console.error('VIRAL_DEMO_FAIL:', e);
      try { writeFileSync(path.resolve('demos/viral-demo-error.log'), String(e?.stack || e)); } catch {}
      app.exit(1);
    }
    return;
  }
  create();
  if (process.argv.includes('--smoke-test') || process.argv.includes('--media-smoke-test')) {
    const w = win!;
    w.webContents.once('did-finish-load', async () => {
      try {
        const ok = await w.webContents.executeJavaScript(
          'new Promise(r=>setTimeout(()=>r(!!document.querySelector(".pro-app")&&!!window.studio&&!!document.querySelector(".pro-titlebar")&&!!document.querySelector(".monitor-stage")),1400))'
        );
        if (!ok) throw Error('Renderer startup failed');
        const layout = await w.webContents.executeJavaScript(
          '(()=>{const m=document.querySelector(".monitor-stage"),dock=document.querySelector(".dv-dockview, .pro-dock-shell"),modes=document.querySelectorAll(".mode-pill").length;return {screen:m?.getBoundingClientRect().height||0,viewport:innerHeight,dock:!!dock,modes};})()'
        );
        if (!layout.dock || layout.modes < 11 || layout.screen < layout.viewport * 0.25) {
          throw Error('Dock layout smoke failed ' + JSON.stringify(layout));
        }
        const studioLayout = await w.webContents.executeJavaScript(`(async()=>{const results=[];for(const mode of ['ai','motion']){document.querySelector('[data-workspace="'+mode+'"]')?.click();await new Promise(r=>setTimeout(r,350));const chat=document.querySelector('[aria-label="Conversational creative studio"]');const next=chat?.nextElementSibling;results.push(!!chat&&!!chat.querySelector('[aria-label="Creative request"]')&&next?.tagName==='DETAILS'&&!next.open);}return results.every(Boolean);})()`);
        if (!studioLayout) throw Error('Chat-first workspace smoke failed');
        if (process.argv.includes('--media-smoke-test')) {
          await mediaSmoke(w);
          // React portals and auto-discovery jobs settle asynchronously after mode switches.
          // Drive the real Chromium input, not a synthetic input on a possibly stale textarea.
          const waitFor = async (stage: string, predicate: string, timeout = 22000) => {
            const until = Date.now() + timeout;
            while (Date.now() < until) {
              const state: any = await w.webContents.executeJavaScript(`(()=>{const panel=document.querySelector('[aria-label="Conversational creative studio"]');const modal=document.querySelector('.pro-modal');return {ok:!!(${predicate}),mode:panel?.getAttribute('data-creative-mode'),task:panel?.getAttribute('data-creative-task'),busy:panel?.getAttribute('data-creative-busy'),modal:modal?.textContent?.slice(0,800),chat:panel?.querySelector('[role="log"]')?.textContent?.slice(-800),check:panel?.querySelector('[data-creative-ready]')?.getAttribute('data-creative-ready')};})()`);
              if(state.modal) throw Error('Creative UI '+stage+': '+state.modal);
              if(state.ok){console.log('CREATIVE UI PASS: '+stage);return;}
              await new Promise(r=>setTimeout(r,100));
            }
            const details = await w.webContents.executeJavaScript(`(()=>{const panel=document.querySelector('[aria-label="Conversational creative studio"]');return {mode:panel?.getAttribute('data-creative-mode'),task:panel?.getAttribute('data-creative-task'),busy:panel?.getAttribute('data-creative-busy'),chat:panel?.querySelector('[role="log"]')?.textContent?.slice(-800),check:panel?.querySelector('[data-creative-ready]')?.parentElement?.textContent?.slice(0,800),input:panel?.querySelector('textarea')?.value};})()`);
            throw Error('Creative UI timeout at '+stage+': '+JSON.stringify(details));
          };
          await w.webContents.executeJavaScript(`document.querySelector('[data-workspace="ai"]')?.click()`);
          await waitFor('AI idea workspace ready', `panel?.getAttribute('data-creative-mode')==='ai'&&panel?.getAttribute('data-creative-task')==='idea'&&panel?.getAttribute('data-creative-busy')==='false'&&panel?.querySelector('textarea:not([disabled])')`);
          await w.webContents.executeJavaScript(`document.querySelector('[aria-label="Creative request"]').focus()`);
          w.webContents.focus();
          await w.webContents.insertText('Hello from Manarah. A short original scene.');
          await waitFor('prompt accepted',`panel?.querySelector('[aria-label="Submit creative request"]:not([disabled])')&&panel?.querySelector('textarea')?.value.includes('Hello from Manarah')`);
          await w.webContents.executeJavaScript(`document.querySelector('[aria-label="Submit creative request"]').click()`);
          await waitFor('storyboard returned',`panel?.querySelector('[aria-label="Creative storyboard"]')&&panel?.querySelector('[aria-label="Creative preflight"]:not([disabled])')`,30000);
          await w.webContents.executeJavaScript(`document.querySelector('[aria-label="Creative preflight"]').click()`);
          await waitFor('preflight ready',`panel?.querySelector('[data-creative-ready="true"]')`,30000);
          console.log('PACKAGED CONVERSATIONAL PLAN AND PREFLIGHT PASSED');
        }
        app.exit(0);
      } catch (e) {
        console.error(e);
        app.exit(1);
      }
    });
    setTimeout(() => { console.error('Smoke test exceeded overall timeout'); app.exit(2); }, process.argv.includes('--media-smoke-test') ? 140000 : 90000).unref();
  }
  app.on('activate', () => {
    if (!win) create();
  });
});

app.on('before-quit', () => {
  void cancel();
});

app.on('window-all-closed', () => {
  if (!process.argv.includes('--render-viral-demo') && process.platform !== 'darwin') app.quit();
});
