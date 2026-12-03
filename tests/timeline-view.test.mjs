import test from 'node:test';
import assert from 'node:assert/strict';
import {geometry,visibleTicks,pointerTime,snapPixels} from '../src/core/timeline-view.mjs';
test('empty project ruler fills viewport and displays 60 seconds, not 1',()=>{
 const g=geometry(0,1140,1),ticks=visibleTicks(g,0,1140);
 assert.equal(g.total,0);assert.ok(g.extent>=60);assert.ok(ticks.at(-1).sec>=50);
 assert.ok(ticks.every((t,i)=>!i||t.x-ticks[i-1].x>=85.99));
 assert.ok(pointerTime(570,0,0,g)>=30);
});
test('short actual duration remains exact and zoom does not overlap labels',()=>{
 for(const z of [.25,1,16]){
  const g=geometry(1,900,z);assert.equal(g.seekLimit,1);
  assert.equal(pointerTime(99999,10,0,g),1);
  const t=visibleTicks(g,0,900);
  assert.ok(t.every((v,i)=>!i||v.x-t[i-1].x>=85.99));
 }
});
test('long timeline virtualizes ticks and scroll offset maps exactly',()=>{
 const g=geometry(7200,1000,16);const scroll=g.scale*3600;
 const t=visibleTicks(g,scroll,1000);assert.ok(t.length<30);
 assert.equal(pointerTime(100,100,scroll,g),3600);
 assert.ok(t.some(x=>x.label.includes(':')));
});
test('snap uses pixels, bounded by real duration and no previous cursor',()=>{
 assert.equal(snapPixels(4.98,[0,5,10],100,10),5);
 assert.equal(snapPixels(4.8,[0,5,10],100,10),4.8);
 assert.equal(snapPixels(10,[11],1,10),10);
});
