/** Pure non-destructive NLE math, Bezier keyframe curves, and timeline editing operations. */

export function cubicBezier(t, x1, y1, x2, y2) {
  const clamped = Math.max(0, Math.min(1, Number(t) || 0));
  if (clamped <= 0) return 0;
  if (clamped >= 1) return 1;
  let u = clamped;
  for (let i = 0; i < 8; i++) {
    const bx = 3 * (1 - u) ** 2 * u * x1 + 3 * (1 - u) * u ** 2 * x2 + u ** 3;
    const dx = 3 * (1 - u) ** 2 * x1 + 6 * (1 - u) * u * (x2 - x1) + 3 * u ** 2 * (1 - x2);
    if (Math.abs(bx - clamped) < 1e-6 || Math.abs(dx) < 1e-7) break;
    u = Math.max(0, Math.min(1, u - (bx - clamped) / dx));
  }
  return 3 * (1 - u) ** 2 * u * y1 + 3 * (1 - u) * u ** 2 * y2 + u ** 3;
}

export function easeProgress(t, easing = 'linear', bezier = null) {
  const p = Math.max(0, Math.min(1, Number(t) || 0));
  if (easing === 'ease-in') return cubicBezier(p, 0.42, 0, 1, 1);
  if (easing === 'ease-out') return cubicBezier(p, 0, 0, 0.58, 1);
  if (easing === 'ease-in-out') return cubicBezier(p, 0.42, 0, 0.58, 1);
  if (easing === 'cubic-bezier' && Array.isArray(bezier) && bezier.length === 4) {
    return cubicBezier(p, bezier[0], bezier[1], bezier[2], bezier[3]);
  }
  return p;
}

export function interpolateKeyframe(keyframes, prop, localTime, fallback) {
  const pts = (keyframes || [])
    .filter((k) => k && k.property === prop && Number.isFinite(k.time) && Number.isFinite(k.value))
    .sort((a, b) => a.time - b.time);
  if (!pts.length) return fallback;
  if (localTime <= pts[0].time) return pts[0].value;
  if (localTime >= pts[pts.length - 1].time) return pts[pts.length - 1].value;
  for (let i = 0; i < pts.length - 1; i++) {
    const a = pts[i];
    const b = pts[i + 1];
    if (localTime >= a.time && localTime <= b.time) {
      const span = b.time - a.time;
      if (span <= 1e-6) return b.value;
      const frac = easeProgress((localTime - a.time) / span, a.easing, a.bezier);
      return a.value + (b.value - a.value) * frac;
    }
  }
  return fallback;
}

export function effectiveClipDuration(clip) {
  const raw = Math.max(0, (clip.end ?? 0) - (clip.start ?? 0));
  const speed = Math.max(0.25, Math.min(4, Number(clip.speed) || 1));
  const freeze = Math.max(0, Number(clip.freezeFrame) || 0);
  return raw / speed + freeze;
}

export function timelineSpans(clips) {
  let end=0;
  return (clips||[]).map((c,i)=>{
    const duration=effectiveClipDuration(c);
    const types=['fade','dissolve','fadeblack','wipeleft','wiperight','slideleft','slideright','smoothleft','smoothright','circleopen'];
    const d=Number(c.transitionIn?.duration ?? .5);
    const overlap=i>0&&types.includes(c.transitionIn?.type)?Math.min(Math.max(.05,Math.min(3,Number.isFinite(d)?d:.5)),duration*.45,end*.45):0;
    const start=end-overlap;
    end=start+duration;
    return {start,end,overlap};
  });
}
export function totalTimelineDuration(clips) {
  return timelineSpans(clips).at(-1)?.end || 0;
}

export function locateClip(clips, time) {
  if (!clips?.length) return null;
  const total = totalTimelineDuration(clips);
  const t = Math.min(Math.max(0, time), Math.max(0, total - 0.001));
  const spans=timelineSpans(clips);
  for (let i = 0; i < clips.length; i++) {
    const c=clips[i],pos=spans[i].start;
    // Select the incoming source in the overlap; exact blended playback is rendered separately.
    if (t < (spans[i+1]?.start ?? spans[i].end) || i === clips.length - 1) {
      const speed = Math.max(0.25, Math.min(4, Number(c.speed) || 1));
      const local = Math.max(0, t - pos);
      const sourceTime = c.reverse ? Math.max(c.start,c.end-local*speed) : Math.min(c.end, c.start + local * speed);
      return { index: i, sourceTime, offset: pos, localTime: local };
    }
  }
  return null;
}

export function clipOffsetAt(clips, index) {
  return timelineSpans(clips)[index]?.start ?? totalTimelineDuration(clips);
}

export function splitClipAt(clips, time) {
  const found = locateClip(clips, time);
  if (!found) return null;
  const c = clips[found.index];
  if(c.reverse||c.freezeFrame||c.cameraTrack||c.keyframes?.length||c.engineMetadata||clips.some(x=>x.transitionIn?.type&&x.transitionIn.type!=='none'))return null;
  const t = found.sourceTime;
  if (t - c.start < 0.15 || c.end - t < 0.15) return null;
  const left = { ...c, end: Number(t.toFixed(3)) };
  const right = { ...c, id: (c.id || 'clip') + '-b-' + Math.random().toString(36).slice(2, 6), start: Number(t.toFixed(3)) };
  return {
    clips: [...clips.slice(0, found.index), left, right, ...clips.slice(found.index + 1)],
    index: found.index + 1,
  };
}

export function rippleDeleteClip(clips, layers, index) {
  if (index < 0 || index >= clips.length || clips.some(x=>x.transitionIn?.type&&x.transitionIn.type!=='none')) return { clips, layers };
  const removedOffset = clipOffsetAt(clips, index);
  const removedDur = effectiveClipDuration(clips[index]);
  const nextClips = clips.filter((_, i) => i !== index);
  const nextLayers = (layers || []).map((l) => {
    if (l.start >= removedOffset + removedDur) {
      return { ...l, start: Math.max(0, Number((l.start - removedDur).toFixed(3))) };
    }
    return l;
  });
  return { clips: nextClips, layers: nextLayers };
}

export function slipClip(clip, deltaSeconds, sourceDuration) {
  const len = clip.end - clip.start;
  const maxStart = Math.max(0, (sourceDuration ?? clip.end) - len);
  const nextStart = Math.max(0, Math.min(maxStart, clip.start + deltaSeconds));
  return { ...clip, start: Number(nextStart.toFixed(3)), end: Number((nextStart + len).toFixed(3)) };
}

export function rollEditClips(clips, boundaryIndex, deltaSeconds, durations = {}) {
  if (boundaryIndex <= 0 || boundaryIndex >= clips.length) return clips;
  const a = clips[boundaryIndex - 1];
  const b = clips[boundaryIndex];
  const nextAEnd = a.end + deltaSeconds;
  const nextBStart = b.start + deltaSeconds;
  const maxA = durations[a.path] ?? a.end + 1000;
  if (nextAEnd - a.start < 0.15 || nextAEnd > maxA + 0.02) return clips;
  if (b.end - nextBStart < 0.15 || nextBStart < 0) return clips;
  return clips.map((c, idx) =>
    idx === boundaryIndex - 1
      ? { ...c, end: Number(nextAEnd.toFixed(3)) }
      : idx === boundaryIndex
      ? { ...c, start: Number(nextBStart.toFixed(3)) }
      : c
  );
}

export function snapTime(candidate, snapPoints, threshold = 0.25) {
  let best = candidate;
  let bestDist = threshold;
  for (const pt of snapPoints || []) {
    const d = Math.abs(candidate - pt);
    if (d <= bestDist) {
      bestDist = d;
      best = pt;
    }
  }
  return Number(Math.max(0, best).toFixed(3));
}

export function formatTimecode(seconds, fps = 30) {
  const s = Math.max(0, Number(seconds) || 0);
  const hrs = Math.floor(s / 3600);
  const mins = Math.floor((s % 3600) / 60);
  const secs = Math.floor(s % 60);
  const frames = Math.floor((s - Math.floor(s)) * fps);
  const pad = (n) => String(n).padStart(2, '0');
  return `${pad(hrs)}:${pad(mins)}:${pad(secs)}:${pad(frames)}`;
}

export function layerTransformAt(layer, time) {
  const local = Math.max(0, Math.min(layer.duration || 0.001, time - (layer.start || 0)));
  const frac = local / Math.max(0.001, layer.duration || 0.001);
  const baseX = (layer.x ?? 0.05) + ((layer.end_x ?? layer.x ?? 0.05) - (layer.x ?? 0.05)) * frac;
  const baseY = (layer.y ?? 0.05) + ((layer.end_y ?? layer.y ?? 0.05) - (layer.y ?? 0.05)) * frac;
  const x = interpolateKeyframe(layer.keyframes, 'x', local, baseX);
  const y = interpolateKeyframe(layer.keyframes, 'y', local, baseY);
  const width = interpolateKeyframe(layer.keyframes, 'width', local, layer.width ?? 0.3);
  const opacity = interpolateKeyframe(layer.keyframes, 'opacity', local, layer.opacity ?? 1);
  const rotation = interpolateKeyframe(layer.keyframes, 'rotation', local, layer.rotation ?? 0);
  return { x, y, width, opacity, rotation };
}
