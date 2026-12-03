import React, { useEffect, useLayoutEffect, useMemo, useRef, useState } from 'react';
import {
  Scissors, Trash2, Magnet, ZoomIn, ZoomOut, Plus, Type, Volume2, VolumeX,
  Lock, Unlock, Eye, EyeOff, Activity, ArrowUp, ArrowDown, Layers, Sparkles,
} from 'lucide-react';
import type { Asset, Keyframe, Lang, Layer, ProjectV2, Track } from '../types/studio';
import { STRINGS } from '../core/i18n';
import {
  effectiveClipDuration, timelineSpans, formatTimecode,
} from '../core/nle.mjs';
import { geometry,visibleTicks,pointerTime,snapPixels } from '../core/timeline-view.mjs';

interface ProTimelineProps {
  lang: Lang;
  project: ProjectV2;
  assets: Record<string, Asset>;
  playhead: number;
  onPlayheadChange: (t: number) => void;
  selectedClip: number;
  onSelectClip: (i: number) => void;
  selectedLayer: number;
  onSelectLayer: (i: number) => void;
  onSplit: () => void;
  onRippleDelete: () => void;
  onToggleProxy: () => void;
  onAddOverlay: () => void;
  onAddAudio: () => void;
  onAddText: () => void;
  onMoveLayer: (index: number, nextStart: number) => void;
  onUpdateTrack: (trackId: string, patch: Partial<Track>) => void;
  onReorderTrack: (trackId: string, dir: -1 | 1) => void;
  onAddKeyframe: (layerIndex: number, kf: Keyframe) => void;
  onOpenEditableMotion: (projectPath: string) => void;
  busy: boolean;
}

function WaveformBars({ peaks }: { peaks?: number[] }) {
  if (!peaks || !peaks.length) return null;
  return (
    <div className="waveform-strip" aria-hidden="true">
      {peaks.slice(0, 64).map((v, idx) => (
        <span key={idx} style={{ height: `${Math.max(10, Math.round(v * 100))}%` }} />
      ))}
    </div>
  );
}

export default function ProTimeline(p: ProTimelineProps) {
  const t = STRINGS[p.lang];
  const tracksRef = useRef<HTMLDivElement>(null);
  const headersRef=useRef<HTMLDivElement>(null);
  const headRef=useRef<HTMLDivElement>(null);
  const capRef=useRef<HTMLDivElement>(null);
  const [viewport,setViewport]=useState(800);
  const [scrollX,setScrollX]=useState(0);
  const [zoom, setZoom] = useState(1);
  const drag=useRef<{id:number;time:number;frame:number|null}|null>(null);
  const latest=useRef(p);latest.current=p;
  const [snapEnabled, setSnapEnabled] = useState(true);
  const [showGraph, setShowGraph] = useState(false);
  const [kfProp, setKfProp] = useState<'x' | 'y' | 'opacity' | 'width'>('x');
  const [kfEasing, setKfEasing] = useState<Keyframe['easing']>('ease-in-out');

  const spans=useMemo(()=>timelineSpans(p.project.clips),[p.project.clips]);
  const total=spans.at(-1)?.end||0;
  const fps=p.project.fps||30;
  const g=useMemo(()=>geometry(total,viewport,zoom),[total,viewport,zoom]);
  const pxPerSec=g.scale;
  const trackWidthPx=g.canvas;
  const ticks=useMemo(()=>visibleTicks(g,scrollX,viewport),[g,scrollX,viewport]);
  useLayoutEffect(()=>{
    const el=tracksRef.current;if(!el)return;
    const update=()=>{if(el.clientWidth>0)setViewport(el.clientWidth);};
    update();const ro=new ResizeObserver(update);ro.observe(el);return()=>ro.disconnect();
  },[]);
  useEffect(()=>()=>{if(drag.current?.frame!=null)cancelAnimationFrame(drag.current.frame);drag.current=null;},[]);
  function positionHead(time:number){
    const x=time*pxPerSec;
    if(headRef.current)headRef.current.style.transform='translate3d('+x+'px,0,0)';
    if(capRef.current)capRef.current.style.transform='translate3d('+x+'px,0,0)';
  }
  useLayoutEffect(()=>{if(!drag.current){const time=Math.max(0,Math.min(g.seekLimit,p.playhead));positionHead(time);if(time!==p.playhead)latest.current.onPlayheadChange(time);}},[p.playhead,pxPerSec,g.seekLimit]);
  function syncScroll(){
    const el=tracksRef.current;if(!el)return;
    setScrollX(el.scrollLeft);
    if(headersRef.current&&headersRef.current.scrollTop!==el.scrollTop)headersRef.current.scrollTop=el.scrollTop;
  }
  function changeZoom(next:number){
    const el=tracksRef.current;const anchor=el?el.scrollLeft+el.clientWidth/2:0;
    const time=anchor/pxPerSec;const z=Math.min(16,Math.max(.25,next));
    const nextScale=geometry(total,viewport,z).scale;setZoom(z);
    requestAnimationFrame(()=>{if(el)el.scrollLeft=Math.max(0,time*nextScale-el.clientWidth/2);});
  }

  const snapPoints = useMemo(() => {
    const pts = total>0?[0,total]:[0];
    spans.forEach(s=>pts.push(s.start,s.end));
    for (const l of p.project.layers) {
      pts.push(l.start, l.start + l.duration);
    }
    return pts;
  }, [spans,p.project.layers,total]);

  function timeAt(clientX:number){
    const el=tracksRef.current;if(!el)return 0;
    return pointerTime(clientX,el.getBoundingClientRect().left,el.scrollLeft,g);
  }
  function beginScrub(e:React.PointerEvent<HTMLElement>){
    if(e.button!==0||drag.current)return;
    e.preventDefault();e.stopPropagation();e.currentTarget.setPointerCapture(e.pointerId);
    const time=timeAt(e.clientX);drag.current={id:e.pointerId,time,frame:null};
    positionHead(time);latest.current.onPlayheadChange(time);
  }
  function moveScrub(e:React.PointerEvent<HTMLElement>){
    const d=drag.current;if(!d||d.id!==e.pointerId)return;
    d.time=timeAt(e.clientX);positionHead(d.time);
    if(d.frame==null)d.frame=requestAnimationFrame(()=>{if(drag.current===d){d.frame=null;latest.current.onPlayheadChange(d.time);}});
  }
  function endScrub(e:React.PointerEvent<HTMLElement>,cancelled=false){
    const d=drag.current;if(!d||d.id!==e.pointerId)return;
    if(d.frame!=null)cancelAnimationFrame(d.frame);
    const raw=cancelled?d.time:timeAt(e.clientX);
    const time=snapEnabled&&!cancelled?snapPixels(raw,snapPoints,pxPerSec,g.seekLimit):raw;
    drag.current=null;positionHead(time);latest.current.onPlayheadChange(time);
    if(e.currentTarget.hasPointerCapture(e.pointerId))e.currentTarget.releasePointerCapture(e.pointerId);
  }
  const scrubHandlers={onPointerDown:beginScrub,onPointerMove:moveScrub,onPointerUp:(e:React.PointerEvent<HTMLElement>)=>endScrub(e),onPointerCancel:(e:React.PointerEvent<HTMLElement>)=>endScrub(e,true),onLostPointerCapture:(e:React.PointerEvent<HTMLElement>)=>endScrub(e,true)};

  function handleLayerDrop(e: React.DragEvent) {
    e.preventDefault();
    const idxStr = e.dataTransfer.getData('application/x-manarah-layer');
    if (idxStr === '' || !tracksRef.current) return;
    const idx = Number(idxStr);
    const layer = p.project.layers[idx];
    if (!layer) return;
    const rect = tracksRef.current.getBoundingClientRect();
    const x = e.clientX - rect.left + tracksRef.current.scrollLeft;
    const raw = Math.max(0, Math.min(Math.max(0, total - layer.duration), x / pxPerSec));
    const next = snapEnabled ? snapPixels(raw,[...snapPoints,p.playhead],pxPerSec,total) : raw;
    p.onMoveLayer(idx, Math.max(0, Math.min(total - layer.duration, next)));
  }

  const orderedTracks = useMemo(()=>[...p.project.tracks].sort((a,b)=>a.order-b.order),[p.project.tracks]);
  const activeLayer: Layer | undefined = p.project.layers[p.selectedLayer];
  // Clip thumbnails, waveform bars and keyframes do not rebuild during scrubbing.
  const lanes=useMemo(()=>orderedTracks.map((trk) => {
              if (trk.kind === 'video') {
                return (
                  <div key={trk.id} className={'track-lane lane-video ' + (trk.locked ? 'locked' : '')}>
                    {p.project.clips.map((c, idx) => {
                      const left = spans[idx].start * pxPerSec;
                      const width = Math.max(1, effectiveClipDuration(c) * pxPerSec);
                      const asset = p.assets[c.path];
                      const isMotionLinked = c.engineMetadata?.engine === 'hyperframes' && c.engineMetadata.projectPath;
                      return (
                        <div
                          key={c.id || idx}
                          className={'clip-block ' + (p.selectedClip === idx && p.selectedLayer < 0 ? 'selected' : '')}
                          style={{ left, width }}
                          onClick={() => {
                            latest.current.onSelectClip(idx);
                            latest.current.onSelectLayer(-1);
                            latest.current.onPlayheadChange(spans[idx].start);
                          }}
                        >
                          {asset?.thumbnails && asset.thumbnails.length > 0 && (
                            <div className="clip-thumbs">
                              {asset.thumbnails.map((th, ti) => (
                                <img key={ti} src={th.dataUrl} alt="" />
                              ))}
                            </div>
                          )}
                          <WaveformBars peaks={asset?.waveform} />
                          <div className="clip-meta">
                            <span className="clip-name">{c.label || asset?.name || c.path.split(/[\\/]/).pop()}</span>
                            <span className="clip-badges">
                              {c.speed && c.speed !== 1 ? `${c.speed}x ` : ''}
                              {c.reverse ? 'REV ' : ''}
                              {c.transitionIn?.type && c.transitionIn.type !== 'none' ? `✦${c.transitionIn.type} ` : ''}
                              {effectiveClipDuration(c).toFixed(1)}s
                            </span>
                            {isMotionLinked && (
                              <button
                                className="reedit-chip"
                                title="Re-open editable HyperFrames project"
                                onClick={(e) => {
                                  e.stopPropagation();
                                  latest.current.onOpenEditableMotion(c.engineMetadata!.projectPath!);
                                }}
                              >
                                <Sparkles size={10} /> Edit
                              </button>
                            )}
                          </div>
                        </div>
                      );
                    })}
                  </div>
                );
              }

              // Filter layers mapped to this track kind
              const laneLayers = p.project.layers
                .map((l, idx) => ({ l, idx }))
                .filter(({ l }) => {
                  if (l.trackId) return l.trackId === trk.id;
                  if (trk.kind === 'audio') return l.kind === 'audio';
                  if (trk.kind === 'text') return l.kind === 'text';
                  if (trk.kind === 'character') return l.kind === 'character';
                  if (trk.kind === 'adjustment') return l.kind === 'adjustment' || l.kind === 'effect';
                  if (trk.kind === 'motion') return ['overlay', 'image', 'motion'].includes(l.kind);
                  return false;
                });

              return (
                <div key={trk.id} className={'track-lane lane-' + trk.kind + (trk.locked ? ' locked' : '')}>
                  {trk.kind === 'subtitle' && p.project.subtitles && (
                    <div className="sub-track-bar" style={{ left: 0, width: Math.max(1, total * pxPerSec) }}>
                      SRT: {p.project.subtitles.split(/[\\/]/).pop()}
                    </div>
                  )}
                  {laneLayers.map(({ l, idx }) => {
                    const left = l.start * pxPerSec;
                    const width = Math.max(1, l.duration * pxPerSec);
                    const asset = l.path ? p.assets[l.path] : undefined;
                    return (
                      <div
                        key={l.id || idx}
                        draggable={!trk.locked && !p.busy}
                        onDragStart={(e) => e.dataTransfer.setData('application/x-manarah-layer', String(idx))}
                        className={'layer-block kind-' + l.kind + (p.selectedLayer === idx ? ' selected' : '')}
                        style={{ left, width }}
                        onClick={() => latest.current.onSelectLayer(idx)}
                      >
                        {l.kind === 'audio' && <WaveformBars peaks={asset?.waveform} />}
                        <span className="layer-label">
                          {l.kind === 'text' ? `T: ${l.text?.slice(0, 26)}` : l.label || l.path?.split(/[\\/]/).pop() || l.kind}
                        </span>
                        {(l.keyframes || []).map((kf, ki) => (
                          <span
                            key={ki}
                            className="kf-diamond"
                            style={{ left: `${(kf.time / Math.max(0.1, l.duration)) * 100}%` }}
                            title={`KF ${kf.property}=${kf.value} @ ${kf.time}s (${kf.easing})`}
                          />
                        ))}
                      </div>
                    );
                  })}
                </div>
              );
            }),[orderedTracks,p.project.clips,p.project.layers,p.project.subtitles,p.assets,p.selectedClip,p.selectedLayer,p.busy,spans,pxPerSec,total]);


  return (
    <div className="pro-timeline" dir="ltr">
      <div className="timeline-toolbar">
        <div className="tl-tools-left">
          <button onClick={p.onSplit} disabled={p.busy || !p.project.clips.length} title="Razor / Split at Playhead (Ctrl+B)">
            <Scissors size={13} /><span>{t.split}</span>
          </button>
          <button onClick={p.onRippleDelete} disabled={p.busy || !p.project.clips.length} title="Ripple Delete Selected Clip">
            <Trash2 size={13} /><span>{t.rippleDel}</span>
          </button>
          <button className={snapEnabled ? 'on' : ''} onClick={() => setSnapEnabled((v) => !v)} title="Toggle Magnetic Snap (S)">
            <Magnet size={13} /><span>{t.snap}</span>
          </button>
          <button className={p.project.proxyEnabled ? 'on' : ''} onClick={p.onToggleProxy} title="Toggle Proxy Playback Mode">
            <Layers size={13} /><span>{t.proxy}</span>
          </button>
          <button className={showGraph ? 'on' : ''} onClick={() => setShowGraph((v) => !v)} title="Keyframe Bezier Graph Editor">
            <Activity size={13} /><span>{t.graphEditor}</span>
          </button>
        </div>

        <div className="tl-tools-right">
          <button onClick={p.onAddText} disabled={p.busy || !p.project.clips.length}><Type size={12} /> {t.addText}</button>
          <button onClick={p.onAddOverlay} disabled={p.busy || !p.project.clips.length}><Plus size={12} /> {t.addOverlay}</button>
          <button onClick={p.onAddAudio} disabled={p.busy || !p.project.clips.length}><Volume2 size={12} /> {t.addAudio}</button>
          <div className="tl-zoom">
            <button onClick={()=>changeZoom(zoom/1.5)} title="Zoom out"><ZoomOut size={12}/></button>
            <input type="range" min={-2} max={4} step={.1} value={Math.log2(zoom)} onChange={e=>changeZoom(2**+e.target.value)} aria-label="Timeline zoom"/>
            <button onClick={()=>changeZoom(zoom*1.5)} title="Zoom in"><ZoomIn size={12}/></button>
            <button onClick={()=>{setZoom(1);if(tracksRef.current)tracksRef.current.scrollLeft=0;}} title="Fit timeline">Fit</button>
          </div>
        </div>
      </div>

      <div className="timeline-body">
        <div className="track-headers" ref={headersRef} onWheel={e=>{if(tracksRef.current)tracksRef.current.scrollTop+=e.deltaY;}}>
          <div className="ruler-corner" data-testid="timeline-time">{formatTimecode(p.playhead, fps)}</div>
          {orderedTracks.map((trk) => (
            <div key={trk.id} className={'track-header kind-' + trk.kind}>
              <div className="th-title">
                <span>{trk.name}</span>
                <div className="th-order">
                  <button onClick={() => p.onReorderTrack(trk.id, -1)} title="Move Up"><ArrowUp size={10} /></button>
                  <button onClick={() => p.onReorderTrack(trk.id, 1)} title="Move Down"><ArrowDown size={10} /></button>
                </div>
              </div>
              <div className="th-controls">
                <button className={trk.muted ? 'active-warn' : ''} onClick={() => p.onUpdateTrack(trk.id, { muted: !trk.muted })} title="Mute">
                  {trk.muted ? <VolumeX size={11} /> : <Volume2 size={11} />}
                </button>
                <button className={trk.solo ? 'active-solo' : ''} onClick={() => p.onUpdateTrack(trk.id, { solo: !trk.solo })} title="Solo">S</button>
                <button className={trk.locked ? 'active-warn' : ''} onClick={() => p.onUpdateTrack(trk.id, { locked: !trk.locked })} title="Lock">
                  {trk.locked ? <Lock size={11} /> : <Unlock size={11} />}
                </button>
                <button className={!trk.visible ? 'active-warn' : ''} onClick={() => p.onUpdateTrack(trk.id, { visible: !trk.visible })} title="Visibility">
                  {trk.visible ? <Eye size={11} /> : <EyeOff size={11} />}
                </button>
              </div>
            </div>
          ))}
        </div>

        <div className="tracks-scroll" ref={tracksRef} onScroll={syncScroll} onDragOver={(e) => e.preventDefault()} onDrop={handleLayerDrop}>
          <div className="tracks-canvas" style={{ width: trackWidthPx }} data-duration={total} data-scale={pxPerSec}>
            <div className="time-ruler" {...scrubHandlers} title={p.lang==='ar'?'اسحب لتغيير موضع المؤشر':'Drag to scrub'}>
              {ticks.map(tick=><span key={tick.sec} className="ruler-tick" style={{left:tick.x}}>{tick.label}</span>)}
              <div ref={capRef} className="playhead-ruler-marker"><div className="playhead-cap"/></div>
            </div>
            <div ref={headRef} className="playhead-line" {...scrubHandlers} aria-label="Drag playhead"/>
            {lanes}
          </div>
        </div>
      </div>

      {/* Keyframe & Bezier Curve Graph Editor Drawer */}
      {showGraph && (
        <div className="graph-editor-drawer">
          <div className="graph-controls">
            <strong>Keyframe Bezier Graph Editor</strong>
            {activeLayer ? (
              <>
                <select value={kfProp} onChange={(e) => setKfProp(e.target.value as any)}>
                  <option value="x">Position X</option>
                  <option value="y">Position Y</option>
                  <option value="width">Scale / Width</option>
                  <option value="opacity">Opacity</option>
                </select>
                <select value={kfEasing} onChange={(e) => setKfEasing(e.target.value as any)}>
                  <option value="linear">Linear</option>
                  <option value="ease-in">Ease In</option>
                  <option value="ease-out">Ease Out</option>
                  <option value="ease-in-out">Ease In-Out (Bezier)</option>
                  <option value="cubic-bezier">Custom Cubic-Bezier</option>
                </select>
                <button
                  onClick={() => {
                    const local = Math.max(0, Math.min(activeLayer.duration, p.playhead - activeLayer.start));
                    const cur = Number((activeLayer as any)[kfProp] ?? (kfProp === 'opacity' ? 1 : 0.25));
                    p.onAddKeyframe(p.selectedLayer, {
                      property: kfProp,
                      time: Number(local.toFixed(2)),
                      value: Number(cur.toFixed(2)),
                      easing: kfEasing,
                      bezier: kfEasing === 'cubic-bezier' ? [0.22, 1, 0.36, 1] : undefined,
                    });
                  }}
                >
                  + Add Keyframe @ Playhead
                </button>
              </>
            ) : (
              <span className="muted">Select an overlay/text layer on the timeline to edit keyframes.</span>
            )}
          </div>
          {activeLayer && (
            <svg className="bezier-svg" viewBox="0 0 360 72" preserveAspectRatio="none">
              <line x1="0" y1="64" x2="360" y2="64" stroke="#2a3345" strokeWidth="1" />
              <line x1="0" y1="8" x2="360" y2="8" stroke="#2a3345" strokeWidth="1" strokeDasharray="3 3" />
              <path
                d={
                  kfEasing === 'linear'
                    ? 'M 8 64 L 352 8'
                    : kfEasing === 'ease-in'
                    ? 'M 8 64 C 150 64, 352 64, 352 8'
                    : kfEasing === 'ease-out'
                    ? 'M 8 64 C 8 8, 210 8, 352 8'
                    : 'M 8 64 C 150 64, 210 8, 352 8'
                }
                fill="none"
                stroke="#2ec4b6"
                strokeWidth="2.5"
              />
              {(activeLayer.keyframes || [])
                .filter((k) => k.property === kfProp)
                .map((k, idx) => (
                  <circle
                    key={idx}
                    cx={8 + (k.time / Math.max(0.1, activeLayer.duration)) * 344}
                    cy={64 - Math.max(0, Math.min(1, k.value)) * 56}
                    r="5"
                    fill="#f4a261"
                  />
                ))}
            </svg>
          )}
        </div>
      )}
    </div>
  );
}
