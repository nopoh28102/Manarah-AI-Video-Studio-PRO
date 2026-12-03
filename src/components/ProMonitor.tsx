import React, { useEffect, useMemo, useRef, useState } from 'react';
import {
  Play, Pause, SkipBack, SkipForward, ChevronLeft, ChevronRight,
  Maximize, Shield, SplitSquareHorizontal, ZoomIn, ZoomOut, Eye, Sparkles,
} from 'lucide-react';
import type { Asset, ColorGrade, Lang, Layer, ProjectV2 } from '../types/studio';
import { STRINGS } from '../core/i18n';
import { locateClip, totalTimelineDuration, layerTransformAt, formatTimecode } from '../core/nle.mjs';

const ASPECT_MAP: Record<string, number> = {
  landscape: 16 / 9,
  portrait: 9 / 16,
  square: 1,
  social_4_5: 4 / 5,
  uhd: 16 / 9,
  cinema_4k: 4096 / 2160,
  draft: 16 / 9,
};

function cssFilterFromGrade(cg?: ColorGrade, quickGrade?: boolean): string {
  if (!cg?.enabled && !quickGrade) return 'none';
  const b = 1 + (cg?.enabled ? cg.brightness : 0.01);
  const c = cg?.enabled ? cg.contrast : 1.05;
  const s = cg?.enabled ? cg.saturation : 1.08;
  const hue = cg?.enabled ? Math.round((cg.tint || 0) * 60) : 0;
  const sepia = cg?.enabled && (cg.temperature || 0) > 0 ? Math.min(0.4, cg.temperature * 0.6) : 0;
  return `brightness(${b.toFixed(2)}) contrast(${c.toFixed(2)}) saturate(${s.toFixed(2)}) hue-rotate(${hue}deg) sepia(${sepia.toFixed(2)})`;
}

interface ProMonitorProps {
  lang: Lang;
  project: ProjectV2;
  assets: Record<string, Asset>;
  playhead: number;
  onPlayheadChange: (t: number) => void;
  playing: boolean;
  onPlayingChange: (v: boolean) => void;
  monitorMode: 'live' | 'source' | 'preview' | 'export' | 'motion';
  onMonitorModeChange: (m: 'live' | 'source' | 'preview' | 'export' | 'motion') => void;
  selectedClipIndex: number;
  proxyAsset: Asset | null;
  exportAsset: Asset | null;
  motionHtml: string;
  onRenderCompositePreview: () => void;
  onRevealExport: () => void;
  busy: boolean;
}

function OverlayNode({ layer, asset, time, playing }: { layer: Layer; asset: Asset; time: number; playing: boolean }) {
  const ref = useRef<HTMLVideoElement>(null);
  const tr = layerTransformAt(layer, time);
  const still = /\.(png|jpe?g|webp|bmp)$/i.test(layer.path || '');

  useEffect(() => {
    const v = ref.current;
    if (!v) return;
    const desired = Math.max(0, time - layer.start);
    if (Number.isFinite(v.duration) && Math.abs(v.currentTime - desired) > 0.22) {
      v.currentTime = Math.min(desired, Math.max(0, v.duration - 0.03));
    }
    if (playing) {
      if (v.paused) void v.play().catch(() => {});
    } else {
      v.pause();
    }
  }, [time, playing, asset.url, layer.start]);

  const style: React.CSSProperties = {
    position: 'absolute',
    left: `${tr.x * 100}%`,
    top: `${tr.y * 100}%`,
    width: `${tr.width * 100}%`,
    opacity: tr.opacity,
    transform: tr.rotation ? `rotate(${tr.rotation}deg)` : undefined,
    pointerEvents: 'none',
    objectFit: 'contain',
  };
  return still ? <img src={asset.url} style={style} alt="" /> : <video ref={ref} src={asset.url} style={style} muted playsInline preload="auto" />;
}

export default function ProMonitor(p: ProMonitorProps) {
  const t = STRINGS[p.lang];
  const stageRef = useRef<HTMLDivElement>(null);
  const videoRef = useRef<HTMLVideoElement>(null);
  const iframeRef = useRef<HTMLIFrameElement>(null);
  const [box, setBox] = useState({ w: 640, h: 360 });
  const [zoom, setZoom] = useState(1);
  const [safeZones, setSafeZones] = useState(false);
  const [aspectGuide, setAspectGuide] = useState<'none' | '9:16' | '1:1' | '4:5'>('none');
  const [beforeAfter, setBeforeAfter] = useState(false);
  const [splitPct, setSplitPct] = useState(50);
  const [playbackRes, setPlaybackRes] = useState<'full' | 'half' | 'quarter'>('full');
  const [shuttleRate, setShuttleRate] = useState(1);
  const [droppedFrames, setDroppedFrames] = useState(0);

  const total = totalTimelineDuration(p.project.clips);
  const fps = p.project.fps || 30;
  const located = locateClip(p.project.clips, p.playhead);
  const desiredSeek=useRef<number|null>(null);
  desiredSeek.current=p.monitorMode==='live'&&located&&!p.playing?located.sourceTime:null;
  const activeClip = located ? p.project.clips[located.index] : p.project.clips[p.selectedClipIndex];
  const clipAsset = activeClip ? p.assets[activeClip.path] : null;
  const videoSrcUrl =
    p.monitorMode === 'preview'
      ? p.proxyAsset?.url
      : p.monitorMode === 'export'
      ? p.exportAsset?.url
      : p.project.proxyEnabled && clipAsset?.proxyUrl
      ? clipAsset.proxyUrl
      : clipAsset?.url;

  const ratio = ASPECT_MAP[p.project.preset] || 16 / 9;
  const canvasW = Math.max(120, Math.min(box.w - 16, (box.h - 16) * ratio) * zoom);
  const canvasH = canvasW / ratio;

  useEffect(() => {
    const el = stageRef.current;
    if (!el) return;
    const ro = new ResizeObserver(([entry]) => setBox({ w: entry.contentRect.width, h: entry.contentRect.height }));
    ro.observe(el);
    return () => ro.disconnect();
  }, []);

  useEffect(() => {
    const v = videoRef.current;
    if (!v || p.monitorMode === 'motion') return;
    const speed = (activeClip?.speed || 1) * shuttleRate;
    v.playbackRate = Math.max(0.25, Math.min(4, speed));
    if (p.monitorMode === 'live' && located && v.readyState > 0) {
      const tolerance=p.playing ? .22 : 1/(fps*2);
      const target=Math.max(0,Math.min(located.sourceTime,Math.max(0,v.duration-.001)));
      if (Number.isFinite(target)&&!v.seeking&&Math.abs(v.currentTime-target)>tolerance) v.currentTime=target;
    }
  }, [p.playhead, located?.index, p.monitorMode, shuttleRate, activeClip?.speed,p.playing,fps,videoSrcUrl]);

  useEffect(() => {
    const v = videoRef.current;
    if (!v || p.monitorMode === 'motion') return;
    if (p.playing) {
      void v.play().catch(() => p.onPlayingChange(false));
    } else {
      v.pause();
    }
  }, [p.playing, videoSrcUrl, located?.index, p.monitorMode]);

  // Sync HyperFrames sandboxed preview when in motion mode
  useEffect(() => {
    if (p.monitorMode === 'motion' && iframeRef.current?.contentWindow) {
      try {
        iframeRef.current.contentWindow.postMessage({ type: 'seek', time: p.playhead }, '*');
      } catch {}
    }
  }, [p.playhead, p.monitorMode]);

  function handleTimeUpdate() {
    const v = videoRef.current;
    if (!v) return;
    try {
      const q = (v as any).getVideoPlaybackQuality?.();
      if (q && typeof q.droppedVideoFrames === 'number') setDroppedFrames(q.droppedVideoFrames);
    } catch {}
    if (!p.playing) return;
    if (p.monitorMode === 'live' && activeClip && located) {
      if (v.currentTime >= activeClip.end - 0.04) {
        if (located.index + 1 < p.project.clips.length) {
          const speed = activeClip.speed || 1;
          p.onPlayheadChange(located.offset + (activeClip.end - activeClip.start) / speed + 0.002);
        } else {
          p.onPlayingChange(false);
          p.onPlayheadChange(Math.max(0, total - 0.001));
        }
      } else {
        const speed = activeClip.speed || 1;
        p.onPlayheadChange(located.offset + Math.max(0, (v.currentTime - activeClip.start) / speed));
      }
    }
  }

  function stepFrame(delta: number) {
    p.onPlayingChange(false);
    const next = Math.max(0, Math.min(Math.max(0, total - 0.001), p.playhead + delta / fps));
    p.onPlayheadChange(Number(next.toFixed(4)));
  }

  function toggleFullscreen() {
    const el = stageRef.current;
    if (!el) return;
    if (document.fullscreenElement) void document.exitFullscreen();
    else void el.requestFullscreen?.().catch(() => {});
  }

  const gradeFilter = useMemo(() => cssFilterFromGrade(p.project.colorGrade, p.project.grade), [p.project.colorGrade, p.project.grade]);
  const visibleVisualLayers = p.project.layers.filter(
    (l) =>
      l.visible !== false &&
      ['overlay', 'image', 'motion', 'character'].includes(l.kind) &&
      l.path &&
      p.assets[l.path] &&
      l.start <= p.playhead &&
      p.playhead < l.start + l.duration
  );
  const visibleTextLayers = p.project.layers.filter(
    (l) => l.visible !== false && l.kind === 'text' && l.text && l.start <= p.playhead && p.playhead < l.start + l.duration
  );

  return (
    <div className="pro-monitor">
      <div className="monitor-topbar">
        <div className="monitor-mode-tabs">
          <button className={p.monitorMode === 'live' ? 'on' : ''} onClick={() => p.onMonitorModeChange('live')}>Live Composite</button>
          <button className={p.monitorMode === 'source' ? 'on' : ''} onClick={() => p.onMonitorModeChange('source')} disabled={!clipAsset}>Source</button>
          <button className={p.monitorMode === 'motion' ? 'on' : ''} onClick={() => p.onMonitorModeChange('motion')} disabled={!p.motionHtml}>
            <Sparkles size={11} /> Motion Live
          </button>
          <button className={p.monitorMode === 'preview' ? 'on' : ''} onClick={() => p.onMonitorModeChange('preview')} disabled={!p.proxyAsset}>Proxy Render</button>
          <button className={p.monitorMode === 'export' ? 'on' : ''} onClick={() => p.onMonitorModeChange('export')} disabled={!p.exportAsset}>Exported</button>
        </div>

        <div className="monitor-overlays-tools">
          <button className={safeZones ? 'on' : ''} onClick={() => setSafeZones((v) => !v)} title={t.safeZones}><Shield size={12} /></button>
          <button className={beforeAfter ? 'on' : ''} onClick={() => setBeforeAfter((v) => !v)} title={t.beforeAfter}><SplitSquareHorizontal size={12} /></button>
          <select className="mini-select" value={aspectGuide} onChange={(e) => setAspectGuide(e.target.value as any)} title="Aspect Ratio Guide">
            <option value="none">Guide: Off</option>
            <option value="9:16">9:16 Reels</option>
            <option value="1:1">1:1 Square</option>
            <option value="4:5">4:5 Social</option>
          </select>
          <select className="mini-select" value={playbackRes} onChange={(e) => setPlaybackRes(e.target.value as any)} title="Preview Resolution">
            <option value="full">Full</option>
            <option value="half">1/2</option>
            <option value="quarter">1/4</option>
          </select>
          <button onClick={() => setZoom((z) => Math.max(0.5, Number((z - 0.25).toFixed(2))))} title="Zoom Out"><ZoomOut size={12} /></button>
          <span className="zoom-badge">{Math.round(zoom * 100)}%</span>
          <button onClick={() => setZoom((z) => Math.min(2, Number((z + 0.25).toFixed(2))))} title="Zoom In"><ZoomIn size={12} /></button>
          <button onClick={toggleFullscreen} title={t.fullscreen}><Maximize size={12} /></button>
        </div>
      </div>

      <div className="monitor-stage" ref={stageRef}>
        {p.monitorMode === 'motion' && p.motionHtml ? (
          <div className="video-canvas" style={{ width: canvasW, height: canvasH }}>
            <iframe
              ref={iframeRef}
              title="HyperFrames Sandboxed Live Preview"
              sandbox="allow-scripts"
              srcDoc={p.motionHtml}
              style={{ width: '100%', height: '100%', border: 0, background: '#09111a' }}
            />
          </div>
        ) : videoSrcUrl ? (
          <div
            className="video-canvas"
            style={{
              width: canvasW,
              height: canvasH,
              imageRendering: playbackRes === 'quarter' ? 'pixelated' : 'auto',
            }}
          >
            <video
              ref={videoRef}
              key={p.monitorMode + ':' + (located?.index ?? 0) + ':' + videoSrcUrl}
              src={videoSrcUrl}
              className="canvas-video"
              style={{
                objectFit: p.project.fit === 'cover' ? 'cover' : 'contain',
                filter: beforeAfter ? 'none' : gradeFilter,
              }}
              playsInline
              preload="auto"
              onLoadedMetadata={() => {
                if (videoRef.current && located && p.monitorMode === 'live') {
                  videoRef.current.currentTime = located.sourceTime;
                  if (p.playing) void videoRef.current.play().catch(() => p.onPlayingChange(false));
                }
              }}
              onSeeked={()=>{const v=videoRef.current;const desired=desiredSeek.current;if(!v||desired===null||v.seeking)return;const target=Math.max(0,Math.min(desired,Math.max(0,v.duration-.001)));if(Number.isFinite(target)&&Math.abs(v.currentTime-target)>1/(fps*2))v.currentTime=target;}}
              onTimeUpdate={handleTimeUpdate}
              onEnded={handleTimeUpdate}
            />

            {/* Before/After live graded comparison overlay */}
            {beforeAfter && (
              <>
                <div
                  className="ba-graded-pane"
                  style={{ clipPath: `inset(0 0 0 ${splitPct}%)`, filter: gradeFilter, backdropFilter: gradeFilter !== 'none' ? gradeFilter : undefined }}
                />
                <div className="ba-divider" style={{ left: `${splitPct}%` }}>
                  <span className="ba-tag left">BEFORE</span>
                  <span className="ba-tag right">AFTER</span>
                </div>
                <input
                  type="range"
                  className="ba-slider"
                  min={5}
                  max={95}
                  value={splitPct}
                  onChange={(e) => setSplitPct(+e.target.value)}
                  aria-label="Before after comparison split"
                />
              </>
            )}

            {/* Live Timed Visual / Motion / Character Layers */}
            {p.monitorMode === 'live' &&
              visibleVisualLayers.map((l) => (
                <OverlayNode key={l.id} layer={l} asset={p.assets[l.path!]} time={p.playhead} playing={p.playing} />
              ))}

            {/* Live Timed Arabic RTL / English Text Layers */}
            {p.monitorMode === 'live' &&
              visibleTextLayers.map((l) => (
                <div
                  key={l.id}
                  className="live-text-layer"
                  dir={l.rtl === false ? 'ltr' : 'rtl'}
                  style={{
                    left: `${(l.x ?? 0.5) * 100}%`,
                    top: `${(l.y ?? 0.82) * 100}%`,
                    color: l.color || '#ffffff',
                    background: l.bgColor ? l.bgColor + 'cc' : 'transparent',
                    fontSize: `${Math.max(12, Math.round((l.fontSize || 38) * (canvasH / 1080)))}px`,
                    opacity: l.opacity ?? 1,
                  }}
                >
                  {l.text}
                </div>
              ))}

            {/* Project opening title live preview */}
            {p.monitorMode === 'live' && p.project.title && p.playhead <= 4.0 && (
              <div className="live-title-badge" dir="rtl">{p.project.title}</div>
            )}

            {/* Safe Zones (Action 90% / Title 80%) */}
            {safeZones && (
              <div className="safe-zones-overlay">
                <div className="safe-action" />
                <div className="safe-title" />
              </div>
            )}

            {/* Aspect Ratio Crop Guides */}
            {aspectGuide !== 'none' && (
              <div className={'aspect-guide guide-' + aspectGuide.replace(':', '_')} />
            )}
          </div>
        ) : (
          <div className="monitor-empty">
            <div className="empty-emblem">◫</div>
            <h3>{t.emptyTitle}</h3>
            <p>{t.emptySub}</p>
          </div>
        )}
      </div>

      <div className="monitor-transport" dir="ltr">
        <div className="transport-left">
          <span className="tc-readout">{formatTimecode(p.playhead, fps)}</span>
          <span className="tc-total">/ {formatTimecode(total, fps)}</span>
        </div>

        <div className="transport-center">
          <button onClick={() => p.onPlayheadChange(0)} title="Jump to Start"><SkipBack size={13} /></button>
          <button onClick={() => stepFrame(-1)} title="Previous Frame (←)"><ChevronLeft size={14} /></button>
          <button className="play-main" onClick={() => p.onPlayingChange(!p.playing)} disabled={!videoSrcUrl} title="Play / Pause (Space)">
            {p.playing ? <Pause size={15} /> : <Play size={15} />}
          </button>
          <button onClick={() => stepFrame(1)} title="Next Frame (→)"><ChevronRight size={14} /></button>
          <button onClick={() => p.onPlayheadChange(Math.max(0, total - 0.01))} title="Jump to End"><SkipForward size={13} /></button>
          <select className="mini-select" value={shuttleRate} onChange={(e) => setShuttleRate(+e.target.value)} title="Playback Speed (J/K/L)">
            <option value={0.5}>0.5x</option>
            <option value={1}>1.0x</option>
            <option value={1.5}>1.5x</option>
            <option value={2}>2.0x</option>
          </select>
        </div>

        <div className="transport-right">
          <button className="mini-action" onClick={p.onRenderCompositePreview} disabled={p.busy || !total}>
            <Eye size={12} /> Render Proxy
          </button>
          {p.exportAsset && (
            <button className="mini-action" onClick={p.onRevealExport}>Show File</button>
          )}
          <span className="telemetry-pill" title="Dropped playback frames & preset">
            {p.project.preset} · {fps}fps · Drop:{droppedFrames}
          </span>
        </div>
      </div>
    </div>
  );
}
