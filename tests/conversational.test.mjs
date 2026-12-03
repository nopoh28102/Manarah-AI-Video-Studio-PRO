import test from 'node:test';
import assert from 'node:assert/strict';
import {inferFormat,needsTopic,composeBrief,replacePlannedScene,preferenceStore,inferSound,brandPalette,applyMotionPalette} from '../src/core/conversational.mjs';
test('Arabic and English social video formats',()=>{
 assert.equal(inferFormat('اعمل ريلز عن اللغة'),'portrait');
 assert.equal(inferFormat('make a square ad'),'square');
 assert.equal(inferFormat('16:9 educational video'),'landscape');
 assert.equal(inferFormat('explain language'),null);
});
test('ask for missing topic without blocking complete requests',()=>{
 assert.equal(needsTopic('اعمل فيديو'),true);
 assert.equal(needsTopic('create a reel'),true);
 assert.equal(needsTopic('اعمل فيديو عن اللغة'),false);
});
test('bounded context retains current request and style',()=>{
 const b=composeBrief('x'.repeat(9000),'NEW REQUEST',[{pacing:'fast-social'}],1500);
 assert.ok(b.length<=1500);assert.ok(b.includes('NEW REQUEST'));assert.ok(b.includes('fast-social'));
});
test('scene revision preserves other scenes and timeline duration',()=>{
 const first={title:'A',duration:5,selected:true,stock:{id:2}};
 const second={title:'B',duration:7,selected:true};
 const p={mode:'idea',scenes:[first,second]};
 const revised=replacePlannedScene(p,0,{title:'New',duration:12,route:'auto',narration:'n'});
 assert.equal(revised.scenes[0].title,'New');assert.equal(revised.scenes[0].duration,5);
 assert.equal(revised.scenes[0].stock,undefined);assert.equal(revised.scenes[1],second);assert.equal(p.scenes[0],first);
 assert.throws(()=>replacePlannedScene(p,2,{title:'bad'}));
 assert.throws(()=>replacePlannedScene({...p,mode:'raw'},0,{title:'bad'}));
});
test('opt-in memory saves only non-sensitive settings',()=>{
 const m=new Map(),s={getItem:k=>m.get(k),setItem:(k,v)=>m.set(k,v),removeItem:k=>m.delete(k)};
 preferenceStore(s,'prefs',{preset:'portrait',music:true,sfx:false,prompt:'private',voice:'secret'});
 assert.deepEqual(preferenceStore(s,'prefs'),{preset:'portrait',music:true,sfx:false});
 assert.equal(m.get('prefs').includes('private'),false);assert.equal(m.get('prefs').includes('secret'),false);
 preferenceStore(s,'prefs',null);assert.equal(preferenceStore(s,'prefs'),null);
});

test('prompt sound intent and brand color safety',()=>{
 assert.deepEqual(inferSound('ريلز بموسيقى وبدون مؤثرات صوتية'),{music:true,sfx:false});
 assert.deepEqual(inferSound('no music with sound effects'),{music:false,sfx:true});
 assert.deepEqual(inferSound('create a reel'),{music:null,sfx:null});
 const palette={bgColor:'#123456',primaryColor:'#AABBCC',accentColor:'#FFFFFF',textColor:'#EFEFEF'};
 assert.equal(brandPalette({...palette,bgColor:'url(x)'}),null);
 const old={background:'#000000',elements:[{kind:'text',color:'#333333',text:'a'}]};
 const updated=applyMotionPalette(old,palette);
 assert.equal(updated.background,palette.bgColor);assert.equal(updated.elements[0].color,palette.textColor);
 assert.equal(old.elements[0].color,'#333333');
});
