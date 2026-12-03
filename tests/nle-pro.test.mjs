import test from 'node:test';
import assert from 'node:assert/strict';
import {
  cubicBezier, easeProgress, interpolateKeyframe, effectiveClipDuration,
  totalTimelineDuration, locateClip, splitClipAt, rippleDeleteClip,
  slipClip, rollEditClips, snapTime, formatTimecode, layerTransformAt,
} from '../src/core/nle.mjs';

test('Bezier curves and keyframe interpolation', () => {
  assert.equal(cubicBezier(0, 0.42, 0, 0.58, 1), 0);
  assert.equal(cubicBezier(1, 0.42, 0, 0.58, 1), 1);
  assert.ok(Math.abs(easeProgress(0.5, 'ease-in-out') - 0.5) < 0.05);
  const kfs = [
    { property: 'opacity', time: 0, value: 0.2, easing: 'ease-in-out' },
    { property: 'opacity', time: 2, value: 1.0, easing: 'linear' },
  ];
  assert.ok(Math.abs(interpolateKeyframe(kfs, 'opacity', 1, 0) - 0.6) < 0.05);
  assert.equal(interpolateKeyframe(kfs, 'opacity', 3, 0), 1.0);
});

test('NLE split, ripple delete, slip, roll, snap and timecode', () => {
  const clips = [
    { id: 'c1', path: 'a.mp4', start: 0, end: 4, speed: 2 }, // effective 2s
    { id: 'c2', path: 'b.mp4', start: 1, end: 5, speed: 1 }, // effective 4s
  ];
  assert.equal(effectiveClipDuration(clips[0]), 2);
  assert.equal(totalTimelineDuration(clips), 6);
  const loc = locateClip(clips, 3);
  assert.equal(loc.index, 1);
  assert.equal(loc.sourceTime, 2);

  const split = splitClipAt(clips, 3);
  assert.equal(split.clips.length, 3);
  assert.equal(split.clips[1].end, 2);
  assert.equal(split.clips[2].start, 2);

  const layers = [{ id: 'l1', kind: 'text', start: 3, duration: 1 }];
  const rippled = rippleDeleteClip(clips, layers, 0);
  assert.equal(rippled.clips.length, 1);
  assert.equal(rippled.layers[0].start, 1);

  const slipped = slipClip(clips[1], 1.5, 10);
  assert.equal(slipped.start, 2.5);
  assert.equal(slipped.end, 6.5);

  const rolled = rollEditClips(clips, 1, 0.5, { 'a.mp4': 10, 'b.mp4': 10 });
  assert.equal(rolled[0].end, 4.5);
  assert.equal(rolled[1].start, 1.5);

  assert.equal(snapTime(2.08, [0, 2.0, 6.0], 0.15), 2.0);
  assert.equal(formatTimecode(65.5, 30), '00:01:05:15');

  const tr = layerTransformAt({ start: 1, duration: 2, x: 0.1, end_x: 0.5, opacity: 0.8 }, 2);
  assert.ok(Math.abs(tr.x - 0.3) < 0.01);
  assert.equal(tr.opacity, 0.8);
});


test('transition overlap and reverse source time are consistent',()=>{
 const c=[{start:0,end:4},{start:0,end:3,transitionIn:{type:'fade',duration:.5}},{start:1,end:3,reverse:true}];
 assert.equal(totalTimelineDuration(c),8.5);
 assert.equal(locateClip(c,3.75).index,1);
 assert.equal(locateClip(c,7).sourceTime,2.5);
 assert.equal(splitClipAt(c,2),null);
});
