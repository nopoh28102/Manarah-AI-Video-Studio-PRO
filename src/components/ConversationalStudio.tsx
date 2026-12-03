import React, {useRef,useState} from 'react';
import type {ProjectV2,Lang,Layer} from '../types/studio';
type Props={project:ProjectV2;lang:Lang;mode:'ai'|'motion';busy:boolean;layer?:Layer;onRunJob:<T=any>(op:string,data:any,onDone?:(r:T)=>void)=>Promise<T|undefined>;onDirectorResult:(r:any)=>void;onApply:(p:ProjectV2)=>void;onInsert:(r:any,start:number,replaceId?:string)=>void};
type Task='idea'|'raw'|'edit'|'motion';
type Message={role:'user'|'studio';text:string};
type Reference={name:string;profile:any};
const MAX_REFS=3;
function styleSummary(refs:Reference[]){
 return refs.map(({profile:p},i)=>({reference:i+1,pacing:p.pacingClass,averageShotSeconds:p.averageShotLengthSec,cutCadence:p.cutCadencePerMin,transition:p.recommendedTransition,visual:p.visualProfile,grade:p.recommendedColorGrade})); 
}
export default function ConversationalStudio(p:Props){
 const tr=(ar:string,en:string)=>p.lang==='ar'?ar:en;
 const api=(window as any).studio;
 const [task,setTask]=useState<Task>(p.mode==='motion'?'motion':p.project.clips.length?'raw':'idea');
 const [provider,setProvider]=useState('local-deterministic'),[text,setText]=useState(''),[messages,setMessages]=useState<Message[]>([]);
 const [refs,setRefs]=useState<Reference[]>([]),[artifact,setArtifact]=useState<any>(null),[check,setCheck]=useState<any>(null);
 const [preset,setPreset]=useState(p.project.preset),[seconds,setSeconds]=useState(6),[start,setStart]=useState(0);
 const [therapy,setTherapy]=useState(true),[music,setMusic]=useState(false),[sfx,setSfx]=useState(false),[voice,setVoice]=useState(''),[paid,setPaid]=useState(false);
 const [replace,setReplace]=useState(false),[working,setWorking]=useState(false);
 const guard=useRef(false),conversation=useRef('');
 const key=JSON.stringify(p.project),valid=artifact?.key===key;
 const busy=p.busy||working;
 const say=(s:string)=>setMessages(v=>[...v,{role:'studio',text:s}]);
 const clear=()=>{setArtifact(null);setCheck(null);};
 const configChange=()=>{clear();conversation.current='';};
 async function serial(fn:()=>Promise<void>){
  if(guard.current||p.busy)return;guard.current=true;setWorking(true);
  try{await fn();}catch(e){say(tr('تعذر التنفيذ: ','Failed: ')+String(e));}finally{guard.current=false;setWorking(false);}
 }
 async function addReference(){
  await serial(async()=>{const picked=await api.pick('video');const file=picked?.[0];if(!file)return;
   const profile=await p.onRunJob('style_analyze',{path:file.path,save:false});
   if(!profile){say(tr('تعذر تحليل المرجع.','Reference analysis failed.'));return;}
   setRefs(v=>[...v,{name:file.name||file.path.split(/[\\/]/).pop(),profile}].slice(0,MAX_REFS));clear();
   say(tr('حللت إيقاع القطع والألوان والصوت محلياً. لن أستخدم لقطات المرجع نفسها.','Measured editing pace, color and audio locally. Reference footage will not be reused.'));
  });
 }
 async function submit(){
  const request=text.trim();if(!request)return;
  await serial(async()=>{
   const external=provider!=='local-deterministic';
   if(external&&(task==='raw'||task==='edit')&&therapy){say(tr('للحفاظ على الخصوصية العلاجية، اختر المحرك المحلي.','For patient privacy, select the local provider.'));return;}
   if(external&&!confirm(tr('إرسال وصف العمل العام وقياسات المراجع ومقتطفات النص عند المونتاج إلى حساب الذكاء الاصطناعي؟ لا ترسل معلومات خاصة أو علاجية.','Send public brief, reference metrics and matching video transcript excerpts (for editing) to the selected AI account? Do not include private or patient information.')))return;
   if((task==='raw'||task==='edit')&&!p.project.clips.length){say(tr('أضف فيديو إلى التايم لاين أولاً.','Import video into the timeline first.'));return;}
   const previous=conversation.current;
   const combined=external&&previous?previous+'\nRevision: '+request:request;
   const style=styleSummary(refs);
   const brief=external&&style.length?combined.slice(0,5000)+'\nReference style metrics (inspiration only; do not copy assets): '+JSON.stringify(style):combined;
   clear();setText('');setMessages(v=>[...v,{role:'user',text:request}]);
   if(task==='motion'){
    const target=replace?p.layer:undefined;
    if(replace&&(!target||target.engineMetadata?.templateId!=='original-scene-v1'||target.locked||p.project.tracks.some(t=>t.id===target.trackId&&t.locked))){say(tr('حدد طبقة موشن غير مقفلة.','Select an unlocked motion layer.'));return;}
    const scene=await p.onRunJob(external?'original_motion_plan':'original_motion_starter',external?{brief:brief.slice(0,8000),provider,preset:p.project.preset,duration:seconds}:{title:request.slice(0,80),points:request.split('\n').slice(1,5),preset:p.project.preset,duration:seconds});
    if(!scene){say(tr('لم يكتمل التصميم.','Motion design failed.'));return;}
    const rendered=await p.onRunJob('original_motion_render',{scene});
    if(!rendered?.media){say(tr('لم يكتمل الرندر.','Motion render failed.'));return;}
    setArtifact({type:'motion',result:rendered,key,replaceId:target?.id,at:target?.start??start});
    say(tr('الموشن جاهز للمعاينة. اكتب طلب تعديل أو أدرجه في التايم لاين.','Motion preview ready. Request a revision or insert it into the timeline.'));
   }else if(task==='edit'){
    const index=await p.onRunJob('creative_index',{project:p.project,therapy,model:''});
    if(!index){say(tr('تعذرت فهرسة الفيديو.','Video indexing failed.'));return;}
    const plan=await p.onRunJob('creative_plan',{project:p.project,request:brief.slice(0,1500),provider,therapy,index});
    if(!plan){say(tr('تعذر إعداد التعديلات.','Edit planning failed.'));return;}
    setArtifact({type:'edit',plan,key});say(tr('التعديلات جاهزة للمراجعة والتطبيق دون تغيير المصدر.','Edits are ready to review and apply non-destructively.'));
   }else{
    const raw=task==='raw';
    const plan=await p.onRunJob(raw?'director_plan_raw':'director_plan_idea',{project:p.project,brief:brief.slice(0,8000),provider,preset:raw?p.project.preset:preset,therapy,trim:false,transcribe:false,vision:'',density:3});
    if(!plan){say(tr('تعذر إعداد خطة الإنتاج.','Production planning failed.'));return;}
    // Reference measurements influence grade without reusing assets; do not retime protected footage.
    if(style.length){
     const grades=style.map(x=>x.grade).filter(Boolean);
     const grade:any={};for(const k of ['contrast','saturation','brightness','vignette']){const values=grades.map(x=>x[k]).filter(Number.isFinite);if(values.length)grade[k]=values.reduce((a,b)=>a+b,0)/values.length;}
     if(!raw||!therapy)plan.project={...plan.project,colorGrade:{...plan.project.colorGrade,...grade,enabled:true},grade:true};
    }
    setArtifact({type:'production',plan,key});
    say(tr('أعددت خطة من ','Prepared a plan with ')+plan.scenes.length+tr(' مشهد. راجعها ثم افحص الجاهزية.',' scenes. Review and run preflight.'));
   }
   conversation.current=combined.slice(-6500);
  });
 }
 async function preflight(){
  if(!valid||artifact?.type!=='production')return;
  await serial(async()=>{const r=await p.onRunJob('pipeline_preflight',{plan:artifact.plan,voice:task==='idea'?voice:'',qualityMode:'off',qualityCalls:0});setCheck(r||null);if(r)say(r.ready?tr('الفحص ناجح؛ يمكنك بدء الإنتاج.','Preflight passed; ready to produce.'):tr('توجد متطلبات ناقصة؛ راجع القائمة.','Requirements missing; review the list.'));});
 }
 async function execute(){
  if(!valid||!check?.ready||artifact?.type!=='production')return;
  await serial(async()=>{
   if(!confirm(tr('اعتماد المشاهد والمصادر والتراخيص وبدء الرندر؟','Approve scenes, sources, licenses and start rendering?')))return;
   if(((task==='idea'&&voice)||(paid&&(music||sfx)))&&!confirm(tr('قد تستهلك خدمات ElevenLabs رصيداً من حسابك. هل توافق؟','ElevenLabs may consume account credits. Approve?')))return;
   const output=await api.output('mp4');if(!output)return;
   const r=await p.onRunJob('director_execute',{plan:artifact.plan,output,voice:task==='idea'?voice:'',music,sfx,fullFrame:task==='idea',encoder:'libx264',performanceMode:'auto',soundOptions:{mode:paid&&(music||sfx)?'compose':'local',approved:paid&&(music||sfx),maxEffects:6,musicVolume:.1,sfxVolume:.16}});
   if(!r){say(tr('لم يكتمل الإنتاج؛ راجع تقرير الخطأ.','Production failed; check the error report.'));return;}
   p.onDirectorResult(r);clear();say(tr('اكتمل الرندر وأُضيف المشروع القابل للتحرير. راجع النتيجة في المعاينة.','Render complete; editable project loaded. Review the result in the monitor.'));
  });
 }
 return <section className="card-section" aria-label="Conversational creative studio">
  <div className="sec-title">{tr('المخرج الإبداعي — بالمحادثة','Conversational Creative Director')}</div>
  <small>{tr('صف ما تريد، أرفق مرجعاً، ثم راجع النتيجة. المحركات تعمل خلف الكواليس.','Describe your goal, attach a reference, then review. Engines run behind the scenes.')}</small>
  <label>{tr('ماذا تريد أن تصنع؟','What are we making?')}<select value={task} disabled={busy} onChange={e=>{setTask(e.target.value as Task);configChange();setMessages([]);}}>
   <option value="idea">{tr('فيديو جديد من فكرة أو سيناريو','New video from idea or script')}</option><option value="raw">{tr('مونتاج وإخراج الفيديو الحالي','Direct the current video')}</option><option value="edit">{tr('تعديل الفيديو بالمحادثة','Edit by conversation')}</option><option value="motion">{tr('تصميم موشن أصلي','Original motion design')}</option>
  </select></label>
  <label>{tr('فريق الذكاء الاصطناعي','AI team')}<select value={provider} disabled={busy} onChange={e=>{setProvider(e.target.value);configChange();}}><option value="local-deterministic">{tr('محلي — قواعد ونص صريح','Local — rules and supplied text')}</option><option value="collaborative">{tr('فريق Claude + Antigravity + Codex','Claude + Antigravity + Codex')}</option><option value="codex">Codex</option><option value="claude">Claude</option><option value="antigravity">Antigravity</option></select></label>
  <div className="mini-card"><button disabled={busy||refs.length>=MAX_REFS} onClick={()=>void addReference()}>{tr('إرفاق فيديو مرجعي','Attach reference video')} ({refs.length}/{MAX_REFS})</button>
  {refs.map((r,i)=><div key={i}><small>{r.name} · {r.profile.pacingClass} · {r.profile.averageShotLengthSec}s</small><button disabled={busy} onClick={()=>{setRefs(v=>v.filter((_,j)=>j!==i));clear();}}>{tr('إزالة','Remove')}</button></div>)}
  {refs.length>0&&<small>{tr('استلهام القياسات البصرية والإيقاع، وليس نسخ المحتوى.','Inspiration from measured visual style and pacing, not content copying.')}</small>}</div>
  {(task==='raw'||task==='edit')&&<label className="check-row"><input type="checkbox" checked={therapy} disabled={busy} onChange={e=>{setTherapy(e.target.checked);clear();}}/>{tr('حماية التوقيت والخصوصية العلاجية','Protect therapeutic timing and privacy')}</label>}
  {task==='idea'&&<label>{tr('مقاس الفيديو','Video format')}<select value={preset} disabled={busy} onChange={e=>{setPreset(e.target.value);clear();}}>{['landscape','portrait','square','uhd','draft'].map(x=><option key={x}>{x}</option>)}</select></label>}
  {task==='motion'&&<><label>{tr('مدة المشهد بالثواني','Scene seconds')}<input type="number" min={2} max={20} value={seconds} disabled={busy} onChange={e=>{setSeconds(Math.max(2,Math.min(20,+e.target.value||2)));clear();}}/></label><label>{tr('موضع الإدراج','Timeline start')}<input type="number" min={0} step={.1} value={start} disabled={busy||replace} onChange={e=>{setStart(Math.max(0,+e.target.value||0));clear();}}/></label>{p.layer?.engineMetadata?.templateId==='original-scene-v1'&&<label><input type="checkbox" checked={replace} disabled={busy} onChange={e=>{setReplace(e.target.checked);clear();}}/>{tr('استبدال مشهد الموشن المحدد','Replace selected motion scene')}</label>}</>}
  <div role="log" aria-live="polite" style={{maxHeight:300,overflowY:'auto'}}>
   {messages.length===0&&<p>{tr('مثال: اصنع ريلز تعليمي عن الفكرة التالية، بأسلوب سريع وهوية احترافية.','Example: create an educational reel about this idea, with fast pacing and professional design.')}</p>}
   {messages.map((m,i)=><div className="mini-card" key={i}><strong>{m.role==='user'?tr('أنت','You'):tr('الاستوديو','Studio')}</strong><p style={{whiteSpace:'pre-wrap',overflowWrap:'anywhere'}}>{m.text}</p></div>)}
  </div>
  <textarea aria-label="Creative request" value={text} maxLength={task==='edit'?1500:6000} disabled={busy} rows={4} onChange={e=>setText(e.target.value)} placeholder={tr('اكتب البرومبت أو طلب التعديل هنا…','Write a prompt or revision here…')}/>
  <button disabled={busy||!text.trim()} onClick={()=>void submit()}>{busy?tr('جارٍ التنفيذ…','Working…'):tr('إرسال إلى المخرج','Send to director')}</button>
  {artifact&&!valid&&<small>{tr('تغير المشروع؛ أعد التخطيط قبل التطبيق.','Project changed; re-plan before applying.')}</small>}
  {artifact?.type==='motion'&&<><video controls src={artifact.result.media.url} style={{width:'100%',maxHeight:240}}/><button disabled={busy||!valid} onClick={()=>{p.onInsert(artifact.result,artifact.at,artifact.replaceId);clear();say(tr('أُدرج المشهد.','Scene inserted.'));}}>{tr('إدراج في التايم لاين','Insert into timeline')}</button></>}
  {artifact?.type==='edit'&&<><small>{artifact.plan.beforeDuration?.toFixed(2)}s → {artifact.plan.afterDuration?.toFixed(2)}s · {artifact.plan.commands?.length} {tr('تعديل','edits')}</small><details><summary>{tr('التعديلات المقترحة','Proposed edits')}</summary>{artifact.plan.commands?.map((c:any,i:number)=><p key={i}>{Object.entries(c).map(([k,v])=>k+': '+String(v)).join(' · ')}</p>)}</details><button disabled={busy||!valid} onClick={()=>void serial(async()=>{if(!confirm(tr('تطبيق التعديلات؟ يمكنك التراجع.','Apply edits? Undo is available.')))return;const r=await p.onRunJob('creative_apply',{project:p.project,plan:artifact.plan,approved:true});if(r?.project){p.onApply(r.project);clear();say(tr('تم تطبيق التعديلات.','Edits applied.'));}})}>{tr('اعتماد وتطبيق التعديلات','Approve and apply edits')}</button></>}
  {artifact?.type==='production'&&<div className="mini-card"><strong>{tr('خطة المشاهد','Storyboard')}</strong>{artifact.plan.scenes.map((s:any,i:number)=><details key={i}><summary>{i+1}. {s.title} · {s.duration}s</summary><p>{s.narration||s.items?.join(' · ')}</p><small>{s.route}</small></details>)}
   <label><input type="checkbox" checked={music} disabled={busy} onChange={e=>{setMusic(e.target.checked);setCheck(null);}}/>{tr('موسيقى خلفية','Background music')}</label><label><input type="checkbox" checked={sfx} disabled={busy} onChange={e=>{setSfx(e.target.checked);setCheck(null);}}/>{tr('مؤثرات صوتية','Sound effects')}</label>
   {(music||sfx)&&<label><input type="checkbox" checked={paid} disabled={busy} onChange={e=>{setPaid(e.target.checked);setCheck(null);}}/>ElevenLabs {tr('توليد مدفوع اختياري','optional paid generation')}</label>}
   {task==='idea'&&<label>{tr('معرف صوت ElevenLabs (اختياري؛ بدونه لا تعليق مولد)','ElevenLabs Voice ID (optional; blank = no generated narration)')}<input value={voice} disabled={busy} onChange={e=>{setVoice(e.target.value);setCheck(null);}}/></label>}
   <button disabled={busy||!valid} onClick={()=>void preflight()}>{tr('فحص الجاهزية','Check readiness')}</button>
   {check&&<><small>{check.ready?tr('جاهز','Ready'):tr('متطلبات ناقصة','Missing requirements')} · {check.estimatedSeconds}s</small>{[...(check.issues||[]),...(check.scenes||[]).flatMap((s:any)=>s.errors.map((e:string)=>s.scene+': '+e))].map((x:any,i:number)=><p key={i}>{x}</p>)}</>}
   <button disabled={busy||!valid||!check?.ready} onClick={()=>void execute()}>{tr('إنتاج الفيديو والرندر','Produce and render video')}</button>
  </div>}
 </section>;
}
