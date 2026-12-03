// Pure, bounded helpers for the conversational production workflow.
export function inferFormat(prompt){
 const s=String(prompt).toLowerCase();
 if(/9\s*[:/]\s*16|\breels?\b|\bshorts?\b|tiktok|ريلز|ريل |تيك توك|عمودي|رأسي/.test(s))return 'portrait';
 if(/1\s*[:/]\s*1|\bsquare\b|مربع/.test(s))return 'square';
 if(/16\s*[:/]\s*9|\blandscape\b|أفقي|افقي/.test(s))return 'landscape';
 return null;
}
export function needsTopic(prompt){
 const s=String(prompt).trim();
 return /^(?:اصنع|اعمل|أنشئ|انشئ|صمم|create|make|generate)\s+(?:فيديو|ريلز|موشن|إعلان|اعلان|a video|a reel|a motion graphic|an ad)[.!؟?\s]*$/i.test(s);
}
export function composeBrief(previous,request,style=[],limit=8000){
 const latest=String(request).trim().slice(0,Math.floor(limit*.65));
 const metrics=style.length?'\nReference measurements (inspiration only): '+JSON.stringify(style).slice(0,Math.floor(limit*.22)):'';
 const head=previous?'Earlier brief: '+String(previous).slice(0,Math.max(0,limit-latest.length-metrics.length-65))+'\nCurrent request: ':'';
 return (head+latest+metrics).slice(0,limit);
}
export function replacePlannedScene(plan,index,newScene){
 if(plan?.mode!=='idea'||!Number.isInteger(index)||index<0||index>=plan.scenes.length||!newScene?.title)throw Error('Invalid scene revision');
 const old=plan.scenes[index];
 // Retain duration and selected state; discard old source and design metadata rather than silently reuse them.
 const {title,items,narration,templateId,route,sfxPrompt}=newScene;
 return {...plan,scenes:plan.scenes.map((s,i)=>i===index?{title,items:items||[],narration:narration||'',templateId,route:route||'auto',sfxPrompt:sfxPrompt||'',duration:old.duration,selected:old.selected}:s)};
}
export function preferenceStore(storage,key,value){
 if(value===null){storage.removeItem(key);return null;}
 if(value!==undefined){
  const safe={preset:['landscape','portrait','square','uhd','draft'].includes(value.preset)?value.preset:'landscape',music:!!value.music,sfx:!!value.sfx};
  storage.setItem(key,JSON.stringify(safe));return safe;
 }
 try{const raw=JSON.parse(storage.getItem(key)||'null');if(!raw)return null;return {preset:['landscape','portrait','square','uhd','draft'].includes(raw.preset)?raw.preset:'landscape',music:raw.music===true,sfx:raw.sfx===true};}catch{return null;}
}

export function inferSound(prompt){
 const s=String(prompt).toLowerCase();
 const music=/(?:without|no) (?:background )?music|بدون موسيقى|من غير موسيقى|بلا موسيقى/.test(s)?false:/music|soundtrack|موسيقى|موسيقي/.test(s)?true:null;
 const sfx=/(?:without|no) (?:sound effects|sfx)|بدون مؤثرات صوتية|من غير مؤثرات/.test(s)?false:/sound effects|\bsfx\b|مؤثرات صوتية/.test(s)?true:null;
 return {music,sfx};
}
export function brandPalette(kit){
 if(!kit)return null;
 const result={};
 for(const k of ['bgColor','primaryColor','accentColor','textColor']){
  if(typeof kit[k]!=='string'||!/^#[0-9a-f]{6}$/i.test(kit[k]))return null;
  result[k]=kit[k];
 }
 return result;
}
export function applyMotionPalette(scene,palette){
 if(!palette)return scene;
 const p=brandPalette(palette);if(!p)throw Error('Invalid brand palette');
 return {...scene,background:p.bgColor,elements:scene.elements.map((e,i)=>({...e,color:e.kind==='text'?p.textColor:i%2===0?p.primaryColor:p.accentColor}))};
}

export function canRetakeClip(project,clip){
 return !!clip&&!!clip.engineMetadata&&clip.volume===0&&!clip.reverse&&!clip.freezeFrame&&(clip.speed??1)===1
  &&Number.isFinite(clip.start)&&Number.isFinite(clip.end)&&clip.start>=0&&clip.end-clip.start>=2&&clip.end-clip.start<=20
  &&!clip.locked&&!project.tracks.some(t=>t.id===clip.trackId&&t.locked);
}
export function replaceRenderedClip(project,id,result){
 const clip=project.clips.find(c=>c.id===id);
 if(!canRetakeClip(project,clip)||!result?.media?.path||!Number.isFinite(result.duration)||result.duration+.05<clip.end-clip.start)throw Error('Retake would alter timing or replace an unsupported/locked clip');
 return {...project,clips:project.clips.map(c=>c.id===id?{...c,path:result.media.path,start:0,end:clip.end-clip.start,engineMetadata:result.engineMetadata}:c)};
}
