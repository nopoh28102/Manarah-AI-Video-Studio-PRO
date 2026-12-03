import React, { useEffect, useRef, useState } from 'react';
import TitleBar from './components/TitleBar';
import DockShell from './components/DockShell';
import MediaBin from './components/MediaBin';
import ProMonitor from './components/ProMonitor';
import ProTimeline from './components/ProTimeline';
import WorkspacePanels from './components/WorkspacePanels';
import { STRINGS } from './core/i18n';
import {
  createInitialProject,
  type Asset,
  type Clip,
  type Keyframe,
  type Lang,
  type Layer,
  type ProjectV2,
  type Track,
  type WorkspaceMode,
} from './types/studio';
import {
  clipOffsetAt,
  rippleDeleteClip,
  splitClipAt,
  totalTimelineDuration,
} from './core/nle.mjs';

const api = (window as any).studio;
const clone = <T,>(v: T): T => JSON.parse(JSON.stringify(v));

export default function App() {
  const [lang, setLang] = useState<Lang>('ar');
  const [mode, setMode] = useState<WorkspaceMode>('editing');
  const [project, setProject] = useState<ProjectV2>(createInitialProject);
  const [projectName, setProjectName] = useState('مشروع منارة الجديد');
  const [assets, setAssets] = useState<Record<string, Asset>>({});
  const [selectedClip, setSelectedClip] = useState(0);
  const [selectedLayer, setSelectedLayer] = useState(-1);
  const [playhead, setPlayhead] = useState(0);
  const [playing, setPlaying] = useState(false);
  const [monitorMode, setMonitorMode] = useState<'live' | 'source' | 'preview' | 'export' | 'motion'>('live');
  const [proxyAsset, setProxyAsset] = useState<Asset | null>(null);
  const [exportAsset, setExportAsset] = useState<Asset | null>(null);
  const [motionHtml, setMotionHtml] = useState('');
  const [activeMotionFolder, setActiveMotionFolder] = useState('');

  const [history, setHistory] = useState<ProjectV2[]>([]);
  const [redoStack, setRedoStack] = useState<ProjectV2[]>([]);
  const [dirty, setDirty] = useState(false);
  const [busy, setBusy] = useState('');
  const [log, setLog] = useState<string[]>([]);
  const [report, setReport] = useState<any>(null);
  const [modal, setModal] = useState<any>(null);
  const [focusMode, setFocusMode] = useState(false);
  const [resetSignal, setResetSignal] = useState(0);

  const lock = useRef(false);
  const t = STRINGS[lang];
  const total = totalTimelineDuration(project.clips);
  useEffect(()=>{if(total>0)setPlayhead(t=>Math.min(t,total));},[total]);

  useEffect(() => {
    document.documentElement.lang = lang;
    document.documentElement.dir = lang === 'ar' ? 'rtl' : 'ltr';
  }, [lang]);

  useEffect(() => {
    return api?.progress?.((event: any) => {
      if (event?.text) setLog((v) => [...v.slice(-249), event.text]);
    });
  }, []);

  // Debounced crash-recovery autosave
  useEffect(() => {
    if (!dirty) return;
    const timer = setTimeout(() => {
      api?.autosave?.({ name: projectName, project }).catch(() => {});
    }, 1400);
    return () => clearTimeout(timer);
  }, [projectName, project, dirty]);

  // Pro NLE keyboard shortcuts
  useEffect(() => {
    function onKeyDown(e: KeyboardEvent) {
      const tag = (e.target as HTMLElement)?.tagName;
      if (tag === 'INPUT' || tag === 'TEXTAREA' || tag === 'SELECT') return;
      if (e.code === 'Space') {
        e.preventDefault();
        setPlaying((v) => !v);
      } else if (e.key === 'ArrowRight') {
        e.preventDefault();
        setPlaying(false);
        setPlayhead((p) => Math.min(Math.max(0, total - 0.001), Number((p + 1 / (project.fps || 30)).toFixed(4))));
      } else if (e.key === 'ArrowLeft') {
        e.preventDefault();
        setPlaying(false);
        setPlayhead((p) => Math.max(0, Number((p - 1 / (project.fps || 30)).toFixed(4))));
      } else if ((e.ctrlKey || e.metaKey) && e.key.toLowerCase() === 'z') {
        e.preventDefault();
        undo();
      } else if ((e.ctrlKey || e.metaKey) && e.key.toLowerCase() === 'y') {
        e.preventDefault();
        redo();
      } else if ((e.ctrlKey || e.metaKey) && e.key.toLowerCase() === 's') {
        e.preventDefault();
        void handleSave();
      } else if (((e.ctrlKey || e.metaKey) && e.key.toLowerCase() === 'b') || e.key.toLowerCase() === 'c') {
        if (!e.ctrlKey && !e.metaKey && e.key.toLowerCase() === 'c') {
          handleSplit();
        } else if (e.ctrlKey || e.metaKey) {
          e.preventDefault();
          handleSplit();
        }
      } else if (e.key.toLowerCase() === 'f') {
        setFocusMode((v) => !v);
      }
    }
    window.addEventListener('keydown', onKeyDown);
    return () => window.removeEventListener('keydown', onKeyDown);
  }, [project, total, history, redoStack, playhead, projectName]);

  function message(s: string) {
    setLog((v) => [...v.slice(-249), s]);
  }

  function remember(a: Asset) {
    setAssets((prev) => ({ ...prev, [a.path]: { ...(prev[a.path] || {}), ...a } }));
  }

  function commitProject(next: ProjectV2) {
    setHistory((h) => [...h.slice(-29), clone(project)]);
    setRedoStack([]);
    setDirty(true);
    setProject(next);
  }

  function patchProject(partial: Partial<ProjectV2>) {
    commitProject({ ...project, ...partial });
  }

  function undo() {
    if (!history.length) return;
    setRedoStack((r) => [...r.slice(-29), clone(project)]);
    setProject(history[history.length - 1]);
    setHistory(history.slice(0, -1));
    setDirty(true);
  }

  function redo() {
    if (!redoStack.length) return;
    setHistory((h) => [...h.slice(-29), clone(project)]);
    setProject(redoStack[redoStack.length - 1]);
    setRedoStack(redoStack.slice(0, -1));
    setDirty(true);
  }

  async function runJob<T = any>(op: string, data: any, onDone?: (r: T) => void): Promise<T | undefined> {
    if (lock.current) return undefined;
    lock.current = true;
    setBusy(op);
    try {
      const result = (await api.run(op, data)) as T;
      setReport(result);
      onDone?.(result);
      return result;
    } catch (e: any) {
      message('Error: ' + e.message);
      setModal({ title: 'Operation Error', text: e.message });
      return undefined;
    } finally {
      lock.current = false;
      setBusy('');
    }
  }

  async function handleImport() {
    const chosen: Asset[] = await api.pick('video');
    if (!chosen?.length) return;
    const added: Clip[] = [];
    for (const a of chosen) {
      remember(a);
      const info = await runJob<any>('probe', { path: a.path });
      if (info?.streams?.some((s: any) => s.codec_type === 'video')) {
        remember({ ...a, duration: info.duration });
        added.push({
          id: 'clip-' + Math.random().toString(36).slice(2, 8),
          trackId: 'trk-video-1',
          path: a.path,
          label: a.name,
          start: 0,
          end: info.duration,
          speed: 1,
          volume: 1,
        });
      }
    }
    if (added.length) {
      patchProject({ clips: [...project.clips, ...added] });
      setSelectedClip(project.clips.length);
      setMonitorMode('live');
      message(`Imported ${added.length} clip(s)`);
    }
  }

  function handleSplit() {
    if (!project.clips.length) return;
    const res = splitClipAt(project.clips, playhead);
    if (!res) {
      message('Move playhead inside a clip away from clip edges before splitting');
      return;
    }
    patchProject({ clips: res.clips });
    setSelectedClip(res.index);
    message('Split clip at ' + playhead.toFixed(2) + 's');
  }

  function handleRippleDelete() {
    if (!project.clips[selectedClip]) return;
    const res = rippleDeleteClip(project.clips, project.layers, selectedClip);
    patchProject({ clips: res.clips, layers: res.layers });
    setSelectedClip(Math.max(0, selectedClip - 1));
  }

  function handleMoveClip(dir: -1 | 1) {
    const next = selectedClip + dir;
    if (next < 0 || next >= project.clips.length) return;
    const arr = [...project.clips];
    [arr[next], arr[selectedClip]] = [arr[selectedClip], arr[next]];
    patchProject({ clips: arr });
    setSelectedClip(next);
  }

  function handleUpdateClip(index: number, partial: Partial<Clip>) {
    patchProject({ clips: project.clips.map((c, i) => (i === index ? { ...c, ...partial } : c)) });
  }

  async function handleAddOverlay() {
    if (total < 0.2) {
      message('Import or generate a video clip first');
      return;
    }
    const chosen: Asset[] = await api.pick('overlay');
    const a = chosen?.[0];
    if (!a) return;
    remember(a);
    const still = /\.(png|jpe?g|webp|bmp)$/i.test(a.path);
    const info = still ? { duration: Math.min(total, 4) } : await runJob<any>('probe', { path: a.path });
    if (!info) return;
    const layer: Layer = {
      id: 'layer-' + Math.random().toString(36).slice(2, 8),
      trackId: 'trk-motion-1',
      kind: still ? 'image' : 'overlay',
      path: a.path,
      label: a.name,
      start: Math.min(playhead, Math.max(0, total - 0.5)),
      duration: Math.min(total, info.duration || 4, 4),
      x: 0.08,
      y: 0.08,
      width: 0.32,
      opacity: 1,
      rotation: 0,
      visible: true,
      keyframes: [],
    };
    patchProject({ layers: [...project.layers, layer] });
    setSelectedLayer(project.layers.length);
  }

  async function handleAddAudio() {
    if (total < 0.2) return;
    const chosen: Asset[] = await api.pick('audio');
    const a = chosen?.[0];
    if (!a) return;
    remember(a);
    const info = await runJob<any>('probe', { path: a.path });
    if (!info) return;
    const layer: Layer = {
      id: 'aud-' + Math.random().toString(36).slice(2, 8),
      trackId: 'trk-audio-1',
      kind: 'audio',
      path: a.path,
      label: a.name,
      start: Math.min(playhead, Math.max(0, total - 0.5)),
      duration: Math.min(total, info.duration || 4),
      volume: 0.85,
      visible: true,
    };
    patchProject({ layers: [...project.layers, layer] });
    setSelectedLayer(project.layers.length);
  }

  function handleAddText() {
    if (total < 0.2) return;
    const layer: Layer = {
      id: 'txt-' + Math.random().toString(36).slice(2, 8),
      trackId: 'trk-text-1',
      kind: 'text',
      label: 'Arabic Title',
      text: 'منارة للتعليم وتطوير المهارات',
      start: Math.min(playhead, Math.max(0, total - 0.5)),
      duration: Math.min(3.5, total),
      x: 0.5,
      y: 0.82,
      fontSize: 44,
      color: '#FFFFFF',
      bgColor: '#0E1B2A',
      rtl: true,
      animation: 'slide-up',
      opacity: 1,
      visible: true,
      keyframes: [],
    };
    patchProject({ layers: [...project.layers, layer] });
    setSelectedLayer(project.layers.length);
  }

  function handleUpdateLayer(index: number, partial: Partial<Layer>) {
    patchProject({ layers: project.layers.map((l, i) => (i === index ? { ...l, ...partial } : l)) });
  }

  function handleAddKeyframe(layerIdx: number, kf: Keyframe) {
    const l = project.layers[layerIdx];
    if (!l) return;
    const nextKfs = [...(l.keyframes || []).filter((k) => !(k.property === kf.property && Math.abs(k.time - kf.time) < 0.05)), kf];
    handleUpdateLayer(layerIdx, { keyframes: nextKfs });
    message(`Added ${kf.property} keyframe @ ${kf.time}s (${kf.easing})`);
  }

  function handleUpdateTrack(trackId: string, partial: Partial<Track>) {
    patchProject({ tracks: project.tracks.map((trk) => (trk.id === trackId ? { ...trk, ...partial } : trk)) });
  }

  function handleReorderTrack(trackId: string, dir: -1 | 1) {
    const sorted = [...project.tracks].sort((a, b) => a.order - b.order);
    const idx = sorted.findIndex((t) => t.id === trackId);
    const target = idx + dir;
    if (idx < 0 || target < 0 || target >= sorted.length) return;
    [sorted[idx], sorted[target]] = [sorted[target], sorted[idx]];
    patchProject({ tracks: sorted.map((t, i) => ({ ...t, order: i })) });
  }

  function handleIngestAudio(r: any) {
    if (!r?.media || !Number.isFinite(r.duration) || r.duration <= 0) return;
    const total = totalTimelineDuration(project.clips);
    if (total <= 0) { remember({...r.media, duration:r.duration}); message('Voice saved to media bin; add video before placing narration.'); return; }
    const start = Math.max(0, Math.min(playhead, total - .1));
    remember({...r.media, duration:r.duration});
    patchProject({layers:[...project.layers,{id:'voice-'+crypto.randomUUID(),kind:'audio',trackId:'trk-audio-1',label:'ElevenLabs voice-over',path:r.media.path,start,duration:Math.min(r.duration,total-start),volume:.9}]});
    message(r.duration>total-start ? 'Voice-over inserted; extend timeline to hear the full saved asset.' : 'Voice-over inserted on independent audio layer.');
  }

  function handleDirectorResult(r: any) {
    if (!r?.project || !r?.media) return;
    (r.directorMedia || []).forEach(remember);
    commitProject({ ...createInitialProject(), ...r.project, schemaVersion: 2 });
    setSelectedClip(0); setSelectedLayer(-1); setPlayhead(0);
    setExportAsset(r.media); setMonitorMode('export');
    message('Executive Director: rendered editable project; original source preserved');
  }

  function handleIngestVisuals(r: any, fullFrame: boolean) {
    const scenes = (r?.scenes || []).filter((s: any) => s.media && s.duration > 0);
    if (!scenes.length) return;
    const layers: Layer[] = scenes.map((s: any) => {
      remember({ ...s.media, duration: s.duration });
      return { id: 'visual-' + crypto.randomUUID(), trackId: 'trk-motion-1', kind: s.kind === 'image' ? 'image' : s.kind === 'overlay' ? 'overlay' : 'motion',
        path: s.media.path, label: s.title, start: s.start, duration: s.duration,
        x: fullFrame ? 0 : 0.55, y: fullFrame ? 0 : 0.06, width: fullFrame ? 1 : 0.4,
        opacity: 1, visible: true, keyframes: [], engineMetadata: s.engineMetadata, provenance: s.provenance };
    });
    patchProject({ layers: [...project.layers, ...layers] });
    setSelectedLayer(project.layers.length);
    message('Added ' + layers.length + ' editable timed visual overlays');
  }

  function handleOriginalMotion(r:any,start:number,replaceId?:string){
    if(!r?.media||!Number.isFinite(r.duration)||r.duration<=0)return;
    if(replaceId){
      const old=project.layers.find(l=>l.id===replaceId);
      if(!old||old.locked||project.tracks.some(t=>t.id===old.trackId&&t.locked)||r.duration+.05<old.duration){message('Retake blocked: locked layer or rendered scene shorter than selected layer.');return;}
      remember({...r.media,duration:r.duration});
      patchProject({layers:project.layers.map(l=>l.id===replaceId?{...l,path:r.media.path,engineMetadata:r.engineMetadata}:l)});
      message('Only selected motion scene replaced. Undo available.');return;
    }
    if(!project.clips.length){handleIngestRendered(r,'Original motion');return;}
    if(start<0||start>=total-.1||project.tracks.some(t=>t.id==='trk-motion-1'&&t.locked)){message('Choose a valid timeline position and unlock the motion track.');return;}
    remember({...r.media,duration:r.duration});
    patchProject({layers:[...project.layers,{id:'original-'+crypto.randomUUID(),trackId:'trk-motion-1',kind:'motion',path:r.media.path,label:'Original motion',start,duration:Math.min(r.duration,total-start),x:0,y:0,width:1,opacity:1,engineMetadata:r.engineMetadata}]});
    setSelectedLayer(project.layers.length);message('Original motion added; editable scene saved.');
  }

  function handleIngestRendered(r: any, label?: string) {
    if (!r?.media || !r?.duration) return;
    remember({ ...r.media, duration: r.duration });
    const newClip: Clip = {
      id: 'clip-' + Math.random().toString(36).slice(2, 8),
      trackId: 'trk-video-1',
      path: r.media.path,
      label: label || r.media.name,
      start: 0,
      end: r.duration,
      speed: 1,
      volume: 1,
      engineMetadata: r.engineMetadata,
    };
    patchProject({ clips: [...project.clips, newClip] });
    setSelectedClip(project.clips.length);
    setExportAsset(r.media);
    setMonitorMode('live');
  }

  async function handleSave() {
    await runJob('project_save', { name: projectName, project }, () => {
      setDirty(false);
      void api.clearRecovery();
      message('Saved project & version snapshot');
    });
  }

  async function handleOpen() {
    await runJob<any[]>('project_list', {}, (rows) => setModal({ title: 'Saved Projects', rows }));
  }

  async function handleLoadProjectByName(n: string) {
    setModal(null);
    const loaded = await runJob<any>('project_load', { name: n });
    if (!loaded) return;
    const paths = [
      ...(loaded.clips || []).map((c: any) => c.path),
      ...(loaded.layers || []).map((l: any) => l.path),
      loaded.music,
      loaded.subtitles,
    ].filter(Boolean);
    const unique = [...new Set<string>(paths)];
    const reopened: Asset[] = unique.length ? await api.reopen(unique) : [];
    if (reopened.length !== unique.length) return;
    reopened.forEach(remember);
    setProjectName(n);
    setProject({ ...createInitialProject(), ...loaded, schemaVersion: 2 });
    setDirty(false);
    setSelectedClip(0);
    setSelectedLayer(-1);
    setPlayhead(0);
  }

  async function handleExport() {
    if (!total) return;
    const output = await api.output('mp4');
    if (!output) return;
    await runJob<any>('render_v2', { project, output }, (r) => {
      if (r?.media) {
        setExportAsset(r.media);
        setMonitorMode('export');
      }
      message('Exported ' + output);
    });
  }

  async function handleAnalyzeMedia(clip: Clip) {
    const wf = await runJob<any>('waveform', { path: clip.path, bins: 80 });
    const th = await runJob<any>('thumbnails', { path: clip.path, count: 6, width: 120 });
    remember({
      ...(assets[clip.path] || { path: clip.path, name: clip.label || 'Clip', url: '' }),
      waveform: wf?.peaks,
      thumbnails: th?.thumbnails,
    });
    message('Extracted real audio waveform & video thumbnails');
  }

  async function handleGenerateProxy(clip: Clip) {
    const res = await runJob<any>('proxy_auto', { source: clip.path });
    if (res?.media) {
      remember({
        ...(assets[clip.path] || { path: clip.path, name: clip.label || 'Clip', url: '' }),
        proxyUrl: res.media.url,
        proxyPath: res.output,
      });
      patchProject({ proxyEnabled: true, proxyMap: { ...project.proxyMap, [clip.path]: res.output } });
      message('Proxy ready & Proxy Mode enabled');
    }
  }

  return (
    <div className="pro-app" dir={lang === 'ar' ? 'rtl' : 'ltr'}>
      <TitleBar
        lang={lang}
        onLangChange={setLang}
        mode={mode}
        onModeChange={setMode}
        projectName={projectName}
        onProjectNameChange={(v) => { setProjectName(v); setDirty(true); }}
        dirty={dirty}
        busy={!!busy}
        canUndo={history.length > 0}
        canRedo={redoStack.length > 0}
        canExport={total > 0}
        focusMode={focusMode}
        onToggleFocus={() => setFocusMode((v) => !v)}
        onResetLayout={() => { setFocusMode(false); setResetSignal((s) => s + 1); }}
        onOpen={handleOpen}
        onSave={handleSave}
        onUndo={undo}
        onRedo={redo}
        onExport={handleExport}
      />

      <DockShell
        focusMode={focusMode}
        resetSignal={resetSignal}
        titles={{
          media: t.mediaBin,
          monitor: t.previewMonitor,
          inspector: t.inspector,
          timeline: t.timeline,
        }}
        panels={{
          media: (
            <MediaBin
              lang={lang}
              project={project}
              assets={assets}
              selectedClip={selectedClip}
              onSelectClip={(i) => {
                setSelectedClip(i);
                setSelectedLayer(-1);
                setPlayhead(clipOffsetAt(project.clips, i));
                setMonitorMode('live');
              }}
              onImport={handleImport}
              onMoveClip={handleMoveClip}
              onDeleteClip={handleRippleDelete}
              onGenerateProxy={handleGenerateProxy}
              onAnalyzeMedia={handleAnalyzeMedia}
              onCheckMissing={() => void runJob('project_missing_media', { project }, (r) => setModal({ title: 'Media Check', text: JSON.stringify(r, null, 2) }))}
              onExportOtio={async () => {
                const out = await api.output('otio');
                if (out) await runJob('otio_export', { project: { ...project, name: projectName }, output: out }, () => message('Exported OpenTimelineIO (.otio)'));
              }}
              onImportOtio={async () => {
                const picked = await api.pick('otio');
                if (!picked?.[0]) return;
                await runJob('otio_import', { path: picked[0].path }, (res: any) => {
                  if (res?.project) {
                    setProjectName(res.name || 'Imported OTIO');
                    setProject({ ...createInitialProject(), ...res.project, schemaVersion: 2 });
                    message('Imported OpenTimelineIO timeline');
                  }
                });
              }}
              busy={!!busy}
            />
          ),
          monitor: (
            <ProMonitor
              lang={lang}
              project={project}
              assets={assets}
              playhead={playhead}
              onPlayheadChange={setPlayhead}
              playing={playing}
              onPlayingChange={setPlaying}
              monitorMode={monitorMode}
              onMonitorModeChange={setMonitorMode}
              selectedClipIndex={selectedClip}
              proxyAsset={proxyAsset}
              exportAsset={exportAsset}
              motionHtml={motionHtml}
              onRenderCompositePreview={() => void runJob<any>('preview', { project }, (r) => { setProxyAsset(r.media); setMonitorMode('preview'); })}
              onRevealExport={() => exportAsset && api.reveal(exportAsset.path)}
              busy={!!busy}
            />
          ),
          inspector: (
            <WorkspacePanels
              lang={lang}
              mode={mode}
              project={project}
              assets={assets}
              selectedClip={selectedClip}
              selectedLayer={selectedLayer}
              busy={!!busy}
              report={report}
              onPatchProject={patchProject}
              onUpdateClip={handleUpdateClip}
              onUpdateLayer={handleUpdateLayer}
              onDeleteLayer={(i) => { patchProject({ layers: project.layers.filter((_, idx) => idx !== i) }); setSelectedLayer(-1); }}
              onRunJob={runJob}
              onIngestRendered={handleIngestRendered}
               onIngestVisuals={handleIngestVisuals}
               onDirectorResult={handleDirectorResult}
               onProductionRecover={async r=>{const pr=r?.project;if(!pr)return;const paths=[...new Set<string>([...(pr.clips||[]).map((c:any)=>c.path),...(pr.layers||[]).map((l:any)=>l.path),pr.music,pr.subtitles].filter(Boolean))];const opened:Asset[]=paths.length?await api.reopen(paths):[];if(opened.length!==paths.length){message('Recovery requires access to all source assets.');return;}opened.forEach(remember);commitProject(pr);setSelectedClip(0);setSelectedLayer(-1);setPlaying(false);setPlayhead(0);setMonitorMode('live');message('Recovered editable checkpoint; unfinished tasks were not rerun.');}}
               onCreativeApply={next=>{commitProject(next);setSelectedClip(0);setSelectedLayer(-1);setPlaying(false);setPlayhead(0);setMonitorMode('live');message('Creative edit applied — Undo available');}}
               onCreativeSeek={time=>{setPlaying(false);setPlayhead(time);setMonitorMode('live');}}
               onOriginalMotion={handleOriginalMotion}
               onIngestAudio={handleIngestAudio}
              onSetMotionHtml={(html) => { setMotionHtml(html); setMonitorMode('motion'); }}
              onLoadProject={(pr, nm) => { setProject(pr); if (nm) setProjectName(nm); }}
              onMessage={message}
              activeMotionFolder={activeMotionFolder}
              onActiveMotionFolderChange={setActiveMotionFolder}
            />
          ),
          timeline: (
            <ProTimeline
              lang={lang}
              project={project}
              assets={assets}
              playhead={playhead}
              onPlayheadChange={time=>{setPlaying(false);setPlayhead(time);setMonitorMode('live');}}
              selectedClip={selectedClip}
              onSelectClip={(i) => { setSelectedClip(i); setMonitorMode('live'); }}
              selectedLayer={selectedLayer}
              onSelectLayer={setSelectedLayer}
              onSplit={handleSplit}
              onRippleDelete={handleRippleDelete}
              onToggleProxy={() => patchProject({ proxyEnabled: !project.proxyEnabled })}
              onAddOverlay={handleAddOverlay}
              onAddAudio={handleAddAudio}
              onAddText={handleAddText}
              onMoveLayer={(idx, nextStart) => handleUpdateLayer(idx, { start: nextStart })}
              onUpdateTrack={handleUpdateTrack}
              onReorderTrack={handleReorderTrack}
              onAddKeyframe={handleAddKeyframe}
              onOpenEditableMotion={(folder) => { setActiveMotionFolder(folder); setMode('motion'); }}
              busy={!!busy}
            />
          ),
        }}
      />

      <footer className="pro-statusbar">
        <span className={'status-dot ' + (busy ? 'busy' : '')} />
        <strong>{busy ? `${t.working}: ${busy}` : t.ready}</strong>
        {busy && <button className="status-btn danger" onClick={() => api.cancel()}>{t.cancel}</button>}
        <span className="status-log">{log.at(-1) || 'Universal Timeline Bridge v2 · Sandboxed Electron'}</span>
        <button className="status-btn" onClick={async () => setModal({ title: 'Job History', text: JSON.stringify(await api.history(), null, 2) })}>{t.history}</button>
        <button className="status-btn" onClick={() => setModal({ title: 'Execution Log', text: log.join('\n') })}>{t.logs}</button>
      </footer>

      {modal && (
        <div className="pro-modal-backdrop" onClick={() => setModal(null)}>
          <div className="pro-modal" onClick={(e) => e.stopPropagation()}>
            <h3>{modal.title}</h3>
            {modal.rows ? (
              <div className="modal-rows">
                {modal.rows.map((r: any) => (
                  <button key={r.name} onClick={() => handleLoadProjectByName(r.name)}>{r.name}</button>
                ))}
              </div>
            ) : (
              <pre dir="ltr">{modal.text}</pre>
            )}
            <div className="modal-foot">
              <button onClick={() => setModal(null)}>Close</button>
            </div>
          </div>
        </div>
      )}
    </div>
  );
}
