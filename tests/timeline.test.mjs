import test from 'node:test';import assert from 'node:assert/strict';import{locate,splitAt,layerPosition,clipOffset}from'../src/timeline.mjs';
const clips=[{path:'a',start:2,end:5},{path:'b',start:1,end:4}];
test('timeline lookup, split and total preservation',()=>{assert.deepEqual(locate(clips,4),{index:1,sourceTime:2,offset:3});const result=splitAt(clips,4);assert.equal(result.clips.length,3);assert.equal(result.clips[1].end,2);assert.equal(result.clips[2].start,2);assert.equal(clipOffset(result.clips,2),4);assert.equal(splitAt(clips,3),null);assert.equal(clips.length,2);});
test('overlay keyframe interpolation',()=>{assert.deepEqual(layerPosition({start:1,duration:2,x:0,y:.1,end_x:.8,end_y:.3},2),{x:.4,y:.2});});
