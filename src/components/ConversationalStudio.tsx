import React, {useRef,useState} from 'react';
import type {ProjectV2,Lang,Layer,Clip,Asset} from '../types/studio';
import {inferFormat,needsTopic,composeBrief,replacePlannedScene,preferenceStore,inferSound,brandPalette,applyMotionPalette,canRetakeClip,replaceRenderedClip} from '../core/conversational.mjs';
type Props={project:ProjectV2;lang:Lang;mode:'ai'|'motion';busy:boolean;layer?:Layer;clip?:Clip;onRunJob:<T=any>(op:string,data:any,onDone?:(r:T)=>void)=>Promise<T|undefined>;onDirectorResult:(r:any)=>void;onApply:(p:ProjectV2,asset?:Asset)=>void;onInsert:(r:any,start:number,replaceId?:string)=>void};
type Task='idea'|'raw'|'edit'|'motion'|'retake';
type Message={role:'user'|'studio';text:string};
type Reference={name:string;profile:any};
const MAX_REFS=3;
function styleSummary(refs:Reference[]){
 return refs.map(({profile:p},i)=>({reference:i+1,pacing:p.pacingClass,averageShotSeconds:p.averageShotLengthSec,cutCadence:p.cutCadencePerMin,transition:p.recommendedTransition,visual:p.visualProfile,temporal:p.temporalProfile,observations:p.observations?.map((x:any)=>({time:x.time,description:String(x.description).slice(0,180)})),grade:p.recommendedColorGrade})); 
}
export default function ConversationalStudio(p:Props){
 const tr=(ar:string,en:string)=>p.lang==='ar'?ar:en;
 const api=(window as any).studio;
 const [task,setTask]=useState<Task>(p.mode==='motion'?'motion':p.project.clips.length?'raw':'idea');
 const [mcpConfig,setMcpConfig]=useState('');
 const [connections,setConnections]=useState<Record<string,string>>({});
 const [provider,setProvider]=useState('local-deterministic'),[text,setText]=useState(''),[messages,setMessages]=useState<Message[]>([]);
 const [refs,setRefs]=useState<Reference[]>([]),[artifact,setArtifact]=useState<any>(null),[check,setCheck]=useState<any>(null);
 const [preset,setPreset]=useState(p.project.preset),[seconds,setSeconds]=useState(6),[start,setStart]=useState(0);
 const [therapy,setTherapy]=useState(true),[music,setMusic]=useState(false),[sfx,setSfx]=useState(false),[voice,setVoice]=useState(''),[paid,setPaid]=useState(false);
 const [replace,setReplace]=useState(false),[working,setWorking]=useState(false);
 const [variants,setVariants]=useState(false),[cloudVariant,setCloudVariant]=useState(false),[cloudQuality,setCloudQuality]=useState(false);
 const [autopilot,setAutopilot]=useState(false),[autoRender,setAutoRender]=useState(false),[visualReference,setVisualReference]=useState(false),[smartQuestions,setSmartQuestions]=useState(false);
 const [revision,setRevision]=useState(-1),[quality,setQuality]=useState(true),[voices,setVoices]=useState<any[]>([]),[clarification,setClarification]=useState('');
 const [brands,setBrands]=useState<any[]>([]),[brandId,setBrandId]=useState('');
 const palette=brandPalette(brands.find(b=>b.id===brandId));
 const memoryKey='manarah-v4-creative-preferences';
 const guard=useRef(false),conversation=useRef('');
 const key=JSON.stringify(p.project),valid=artifact?.key===key;
 const busy=p.busy||working;
 const say=(s:string)=>setMessages(v=>[...v,{role:'studio',text:s}]);
 const clear=()=>{setArtifact(null);setCheck(null);setRevision(-1);};
 const configChange=()=>{clear();conversation.current='';setClarification('');};
 async function serial(fn:()=>Promise<void>){
  if(guard.current||p.busy)return;guard.current=true;setWorking(true);
  try{await fn();}catch(e){say(tr('تعذر التنفيذ: ','Failed: ')+String(e));}finally{guard.current=false;setWorking(false);}
 }
 async function addReference(){
  await serial(async()=>{const picked=await api.pick('video');const file=picked?.[0];if(!file)return;
   const visual=visualReference&&confirm(tr('أوافق على إرسال أربع لقطات من الفيديو المرجعي العام إلى Codex.','I approve sending four sampled frames from this public reference to Codex.'));
   const profile=await p.onRunJob('conversational_reference',{path:file.path,visual,approved:visual});
   if(!profile){say(tr('تعذر تحليل المرجع.','Reference analysis failed.'));return;}
   setRefs(v=>[...v,{name:file.name||file.path.split(/[\\/]/).pop(),profile}].slice(0,MAX_REFS));clear();
   say(visual?tr('تم تحليل القياسات المحلية وأربع لقطات بصرياً.','Local metrics and four visual samples analyzed.'):tr('حللت إيقاع القطع والألوان والصوت محلياً. لن أستخدم لقطات المرجع نفسها.','Measured editing pace, color and audio locally. Reference footage will not be reused.'));
  });
 }
 async function submit(){
  const request=text.trim();if(!request)return;
  if((task==='idea'||task==='motion')&&needsTopic(request)&&!clarification&&revision<0){setClarification(request);setMessages(v=>[...v,{role:'user',text:request}]);setText('');say(tr('ما الموضوع أو الرسالة التي تريد إيصالها؟','What topic or message should the video communicate?'));return;}
  await serial(async()=>{
   const external=provider!=='local-deterministic';
   if(external&&(task==='raw'||task==='edit')&&therapy){say(tr('للحفاظ على الخصوصية العلاجية، اختر المحرك المحلي.','For patient privacy, select the local provider.'));return;}
   if(external&&!confirm(tr('إرسال وصف العمل العام وقياسات المراجع ومقتطفات النص عند المونتاج إلى حساب الذكاء الاصطناعي؟ لا ترسل معلومات خاصة أو علاجية.','Send public brief, reference metrics and matching video transcript excerpts (for editing) to the selected AI account? Do not include private or patient information.')))return;
   if((task==='raw'||task==='edit')&&!p.project.clips.length){say(tr('أضف فيديو إلى التايم لاين أولاً.','Import video into the timeline first.'));return;}
   if(smartQuestions&&external&&task!=='retake'&&!clarification&&!conversation.current&&revision<0){
    const result=await p.onRunJob('conversational_clarify',{brief:request,provider:provider==='collaborative'?'codex':provider,task,approved:true});
    if(!result){say(tr('تعذر الاستفسار الذكي؛ أعد المحاولة أو أوقفه.','AI clarification failed; retry or disable it.'));return;}
    if(result.question){setClarification(request);setMessages(v=>[...v,{role:'user',text:request}]);setText('');say(result.question);return;}
   }
   const actual=clarification?clarification+'\n'+request:request;setClarification('');
   const previous=conversation.current,format=inferFormat(actual)||preset;
   const sound=inferSound(actual),nextMusic=sound.music??music,nextSfx=sound.sfx??sfx;
   setMusic(nextMusic);setSfx(nextSfx);
   if(task==='idea')setPreset(format);
   const style=styleSummary(refs);
   const inspiration=palette?[...style,{brandPalette:palette}]:style;
   const brief=external?composeBrief(previous,actual,inspiration,task==='motion'||task==='retake'||task==='edit'?1500:8000):actual;
   setText('');setMessages(v=>[...v,{role:'user',text:request}]);
   if(task==='idea'&&revision>=0&&valid&&artifact?.type==='production'){
    const target=artifact.plan.scenes[revision];
    const prompt=external?composeBrief('Revise this single scene only. Return one scene: '+JSON.stringify({title:target.title,narration:target.narration,items:target.items}),actual,style,8000):actual;
    const result=await p.onRunJob('director_plan_idea',{brief:prompt,preset:artifact.plan.project.preset,provider});
    if(!result?.scenes?.length){say(tr('تعذر تعديل المشهد؛ احتفظت بالخطة السابقة.','Revision failed; previous plan retained.'));return;}
    setArtifact({...artifact,plan:replacePlannedScene(artifact.plan,revision,result.scenes[0])});setCheck(null);setRevision(-1);say(tr('تم تعديل المشهد المحدد فقط في الخطة.','Only the selected storyboard scene was revised.'));return;
   }
   clear();
   if(task==='retake'){
    const clip=p.clip;if(!canRetakeClip(p.project,clip)){say(tr('حدد مشهداً مولداً صامتاً وغير مقفل، مدته 2–20 ثانية.','Select an unlocked muted generated clip, 2–20 seconds long.'));return;}
    const length=clip!.end-clip!.start;
    const prior=clip!.engineMetadata?.editableProps?.scene;
    const prompt=external?composeBrief(prior?JSON.stringify({previousDesign:prior}):String(clip!.label||'Selected generated visual'),actual,inspiration,1500):actual;
    const scene=await p.onRunJob(external?'original_motion_plan':'original_motion_starter',external?{brief:prompt,provider,preset:p.project.preset,duration:length}:{title:actual.slice(0,80),points:[],preset:p.project.preset,duration:length});
    if(!scene)return;
    const result=await p.onRunJob('original_motion_render',{scene:applyMotionPalette(scene,palette)});
    if(!result?.media)return;
    setArtifact({type:'retake',result,key,clipId:clip!.id});say(tr('المشهد البديل جاهز؛ لن تتغير المسارات الصوتية أو توقيت المشاهد الأخرى.','Replacement visual ready; audio tracks and other scene timing remain unchanged.'));
   }else if(task==='motion'){
    const target=replace?p.layer:undefined;
    if(replace&&(!target||target.engineMetadata?.templateId!=='original-scene-v1'||target.locked||p.project.tracks.some(t=>t.id===target.trackId&&t.locked))){say(tr('حدد طبقة موشن غير مقفلة.','Select an unlocked motion layer.'));return;}
    const oldScene=target?.engineMetadata?.editableProps?.scene;
    const sceneSeconds=target?Math.max(seconds,target.duration):seconds;
    if(sceneSeconds>20){say(tr('مدة المشهد أكبر من الحد المدعوم.','Scene exceeds supported duration.'));return;}
    const motionBrief=oldScene&&external?composeBrief(JSON.stringify({previousDesign:oldScene}),actual,inspiration,1500):brief;
    const scene=await p.onRunJob(external?'original_motion_plan':'original_motion_starter',external?{brief:motionBrief.slice(0,1500),provider,preset:p.project.preset,duration:sceneSeconds}:{title:actual.split('\n').pop()!.slice(0,80),points:actual.split('\n').slice(1,5),preset:p.project.preset,duration:sceneSeconds});
    if(!scene){say(tr('لم يكتمل التصميم.','Motion design failed.'));return;}
    const rendered=await p.onRunJob('original_motion_render',{scene:applyMotionPalette(scene,palette)});
    if(!rendered?.media){say(tr('لم يكتمل الرندر.','Motion render failed.'));return;}
    let alternative:any=null;
    let verdict:any=null;
    if(variants){
     const altPalette=palette?{...palette,primaryColor:palette.accentColor,accentColor:palette.primaryColor}:{bgColor:'#171B32',textColor:'#F8F4ED',primaryColor:'#D9A35E',accentColor:'#6488D2'};
     const beforeScene=applyMotionPalette(scene,palette),afterScene=applyMotionPalette(scene,altPalette);
     alternative=await p.onRunJob('original_motion_render',{scene:afterScene});
     if(alternative?.media){
      const visual=cloudVariant&&confirm(tr('إرسال أربع لقطات من التصميمين العامين إلى Codex ومقارنتهما؟ حتى 3 طلبات.','Send four sampled frames from both public designs to Codex and compare? Up to three requests.'));
      verdict=await p.onRunJob('conversational_compare',{before:rendered.media.path,after:alternative.media.path,beforeScene,afterScene,visual,approved:visual});
     }
    }
    const preferAlt=verdict?.choice==='after'&&alternative?.media;
    setArtifact({type:'motion',result:preferAlt?alternative:rendered,alternative:alternative?.media?(preferAlt?rendered:alternative):null,verdict,key,replaceId:target?.id,at:target?.start??start});
    if(verdict)say(tr('المقارنة: ','Comparison: ')+verdict.reason);
    say(tr('الموشن جاهز للمعاينة. اكتب طلب تعديل أو أدرجه في التايم لاين.','Motion preview ready. Request a revision or insert it into the timeline.'));
   }else if(task==='edit'){
    const index=await p.onRunJob('creative_index',{project:p.project,therapy,model:''});
    if(!index){say(tr('تعذرت فهرسة الفيديو.','Video indexing failed.'));return;}
    const plan=await p.onRunJob('creative_plan',{project:p.project,request:brief.slice(0,1500),provider,therapy,index});
    if(!plan){say(tr('تعذر إعداد التعديلات.','Edit planning failed.'));return;}
    setArtifact({type:'edit',plan,key});say(tr('التعديلات جاهزة للمراجعة والتطبيق دون تغيير المصدر.','Edits are ready to review and apply non-destructively.'));
   }else{
    const raw=task==='raw';
    const plan=await p.onRunJob(raw?'director_plan_raw':'director_plan_idea',{project:p.project,brief:brief.slice(0,8000),provider,preset:raw?p.project.preset:format,therapy,trim:false,transcribe:false,vision:'',density:3});
    if(!plan){say(tr('تعذر إعداد خطة الإنتاج.','Production planning failed.'));return;}
    // Reference measurements influence grade without reusing assets; do not retime protected footage.
    if(style.length){
     const grades=style.map(x=>x.grade).filter(Boolean);
     const grade:any={};for(const k of ['contrast','saturation','brightness','vignette']){const values=grades.map(x=>x[k]).filter(Number.isFinite);if(values.length)grade[k]=values.reduce((a,b)=>a+b,0)/values.length;}
     if(!raw||!therapy)plan.project={...plan.project,colorGrade:{...plan.project.colorGrade,...grade,enabled:true},grade:true};
    }
    if(quality&&task==='idea'){const directed=await p.onRunJob('director_art_direction',{plan,style:'editorial'});if(directed)Object.assign(plan,directed);}
    setArtifact({type:'production',plan,key});
    say(tr('أعددت خطة من ','Prepared a plan with ')+plan.scenes.length+tr(' مشهد.',' scenes.'));
    if(autopilot){const result=await p.onRunJob('pipeline_preflight',{plan,voice:raw?'':voice,qualityMode:quality?(cloudQuality&&!(raw&&therapy)?'cloud':'local'):'off',qualityCalls:quality&&cloudQuality&&!(raw&&therapy)?8:0});setCheck(result||null);if(result?.ready){say(tr('فحص الجاهزية التلقائي ناجح؛ راجع الخطة واعتمد الرندر.','Automatic preflight passed; review the plan and approve rendering.'));if(autoRender)await renderPlan(plan,nextMusic,nextSfx);}else{say(tr('الإنتاج توقف عند متطلبات الجاهزية.','Autopilot paused at preflight requirements.'));}}
    else say(tr('راجع الخطة ثم افحص الجاهزية.','Review and run preflight.'));
   }
   conversation.current=external?composeBrief(previous,actual,[],6500):actual.slice(0,6500);
  });
 }
 async function preflight(){
  if(!valid||artifact?.type!=='production')return;
  await serial(async()=>{const r=await p.onRunJob('pipeline_preflight',{plan:artifact.plan,voice:task==='idea'?voice:'',qualityMode:quality?(cloudQuality&&!(task==='raw'&&therapy)?'cloud':'local'):'off',qualityCalls:quality&&cloudQuality&&!(task==='raw'&&therapy)?8:0});setCheck(r||null);if(r)say(r.ready?tr('الفحص ناجح؛ يمكنك بدء الإنتاج.','Preflight passed; ready to produce.'):tr('توجد متطلبات ناقصة؛ راجع القائمة.','Requirements missing; review the list.'));});
 }
 async function renderPlan(plan:any,useMusic=music,useSfx=sfx){
   const preview=plan.scenes.filter((s:any)=>s.selected!==false).map((s:any,i:number)=>(i+1)+'. '+s.title+' ('+s.duration+'s) · '+s.route).join('\n');
   if(!confirm(tr('اعتماد المشاهد والمصادر والتراخيص وبدء الرندر؟','Approve scenes, sources, licenses and start rendering?')+'\n\n'+preview))return;
   if(((task==='idea'&&voice)||(paid&&(useMusic||useSfx)))&&!confirm(tr('قد تستهلك خدمات ElevenLabs رصيداً من حسابك. هل توافق؟','ElevenLabs may consume account credits. Approve?')))return;
   const useCloudQuality=quality&&cloudQuality&&!(task==='raw'&&therapy);
   if(useCloudQuality&&!confirm(tr('المراجعة البصرية قد ترسل لقطات ونصوص المشاهد العامة إلى Codex وتستخدم حتى 8 طلبات. هل توافق؟','Visual review may send public scene frames and text to Codex and use up to eight requests. Approve?')))return;
   const output=await api.output('mp4');if(!output)return;
   const r=await p.onRunJob('director_execute',{plan,output,voice:task==='idea'?voice:'',music:useMusic,sfx:useSfx,fullFrame:task==='idea',encoder:'libx264',performanceMode:'auto',qualityOptions:quality?{mode:useCloudQuality?'cloud':'local',maxScenes:2,maxCalls:useCloudQuality?8:0,approved:true}:undefined,soundOptions:{mode:paid&&(useMusic||useSfx)?'compose':'local',approved:paid&&(useMusic||useSfx),maxEffects:6,musicVolume:.1,sfxVolume:.16}});
   if(!r?.project||!r?.media){say(tr('لم يكتمل الإنتاج؛ راجع تقرير الخطأ.','Production failed; check the error report.'));return;}
   p.onDirectorResult(r);clear();say(tr('اكتمل الرندر وأُضيف المشروع القابل للتحرير. راجع النتيجة في المعاينة.','Render complete; editable project loaded. Review the result in the monitor.'));
 }
 async function execute(){if(!valid||!check?.ready||artifact?.type!=='production')return;await serial(()=>renderPlan(artifact.plan));}
 return <section className="card-section" aria-label="Conversational creative studio" data-creative-mode={p.mode} data-creative-task={task} data-creative-busy={String(busy)}>
  <div className="sec-title">{tr('المخرج الإبداعي — بالمحادثة','Conversational Creative Director')}</div>
  <small>{tr('صف ما تريد، أرفق مرجعاً، ثم راجع النتيجة. المحركات تعمل خلف الكواليس.','Describe your goal, attach a reference, then review. Engines run behind the scenes.')}</small>
  <div role="log" aria-live="polite" style={{maxHeight:300,overflowY:'auto'}}>
   {messages.length===0&&<p>{tr('مثال: اصنع ريلز تعليمي عن الفكرة التالية، بأسلوب سريع وهوية احترافية.','Example: create an educational reel about this idea, with fast pacing and professional design.')}</p>}
   {messages.map((m,i)=><div className="mini-card" key={i}><strong>{m.role==='user'?tr('أنت','You'):tr('الاستوديو','Studio')}</strong><p style={{whiteSpace:'pre-wrap',overflowWrap:'anywhere'}}>{m.text}</p></div>)}
  </div>
  {revision>=0&&<div className="mini-card"><small>{tr('تعديل المشهد ','Revising scene ')}{revision+1}</small><button disabled={busy} onClick={()=>setRevision(-1)}>{tr('إلغاء','Cancel')}</button></div>}
  <textarea aria-label="Creative request" value={text} maxLength={task==='edit'?1500:6000} disabled={busy} rows={4} onChange={e=>setText(e.target.value)} placeholder={tr('اكتب البرومبت أو طلب التعديل هنا…','Write a prompt or revision here…')}/>
  <button aria-label="Submit creative request" disabled={busy||!text.trim()} onClick={()=>void submit()}>{busy?tr('جارٍ التنفيذ…','Working…'):tr('إرسال إلى المخرج','Send to director')}</button>
  <div className="mini-card"><label><input type="checkbox" checked={visualReference} disabled={busy} onChange={e=>setVisualReference(e.target.checked)}/>{tr('تحليل بصري اختياري للمراجع العامة عبر Codex','Optional Codex visual analysis of public references')}</label><button disabled={busy||refs.length>=MAX_REFS} onClick={()=>void addReference()}>{tr('إرفاق فيديو مرجعي','Attach reference video')} ({refs.length}/{MAX_REFS})</button>
  {refs.map((r,i)=><div key={i}><small>{r.name} · {r.profile.pacingClass} · {r.profile.averageShotLengthSec}s · {r.profile.evidenceLevel}</small>{r.profile.observations?.length>0&&<details><summary>{tr('الملاحظات البصرية','Visual observations')}</summary>{r.profile.observations.map((o:any,j:number)=><p key={j}>{o.time}s · {o.description}</p>)}</details>}<button disabled={busy} onClick={()=>{setRefs(v=>v.filter((_,j)=>j!==i));clear();}}>{tr('إزالة','Remove')}</button></div>)}
  {refs.length>0&&<small>{tr('استلهام القياسات البصرية والإيقاع، وليس نسخ المحتوى.','Inspiration from measured visual style and pacing, not content copying.')}</small>}</div>
  <details className="mini-card"><summary>{tr('طريقة العمل والمحركات والإعدادات','Workflow, AI engines and settings')}</summary>
  <label>{tr('ماذا تريد أن تصنع؟','What are we making?')}<select value={task} disabled={busy} onChange={e=>{setTask(e.target.value as Task);configChange();setMessages([]);}}>
   <option value="idea">{tr('فيديو جديد من فكرة أو سيناريو','New video from idea or script')}</option><option value="raw">{tr('مونتاج وإخراج الفيديو الحالي','Direct the current video')}</option><option value="edit">{tr('تعديل الفيديو بالمحادثة','Edit by conversation')}</option><option value="retake">{tr('استبدال مشهد مرئي مولد بعد الرندر','Retake a rendered generated visual')}</option><option value="motion">{tr('تصميم موشن أصلي','Original motion design')}</option>
  </select></label>
  <label>{tr('طريقة العمل','Workflow')}<select value={autopilot?'auto':'guided'} disabled={busy} onChange={e=>setAutopilot(e.target.value==='auto')}><option value="guided">{tr('مساعد إبداعي — خطوة بخطوة','Creative copilot — step by step')}</option><option value="auto">{tr('تخطيط وفحص تلقائي ثم اعتماد الرندر','Automatic planning and preflight, then render approval')}</option></select></label>
  <label>{tr('فريق الذكاء الاصطناعي','AI team')}<select value={provider} disabled={busy} onChange={e=>{setProvider(e.target.value);configChange();}}><option value="local-deterministic">{tr('محلي — قواعد ونص صريح','Local — rules and supplied text')}</option><option value="collaborative">{tr('فريق Claude + Antigravity + Codex','Claude + Antigravity + Codex')}</option><option value="codex">Codex</option><option value="claude">Claude</option><option value="antigravity">Antigravity</option></select></label>
  <details><summary>{tr('ربط الاستوديو بشات IDE عبر MCP','Connect IDE chat via MCP')}</summary><small>{tr('انسخ إعداد الاتصال إلى عميل MCP المحلي. سيستخدم الشات نفسه لتصميم المشاهد، ويحفظ منارة الفيديو والمشروع.','Copy the configuration to your local MCP client. The chat authors scenes; Manarah renders and saves them.')}</small><button disabled={busy} onClick={async()=>{try{setMcpConfig(JSON.stringify(await api.mcpConfig(),null,2));}catch(e){say(String(e));}}}>{tr('إنشاء إعداد الاتصال','Generate connection config')}</button>{mcpConfig&&<><textarea readOnly aria-label="MCP configuration" value={mcpConfig} rows={8}/><button onClick={()=>void navigator.clipboard.writeText(mcpConfig).catch(()=>say(tr('انسخ النص يدوياً','Copy text manually')))}>{tr('نسخ','Copy')}</button></>}</details>
  <details><summary>{tr('التحقق من حسابات الذكاء الاصطناعي','Verify AI account connections')}</summary><small>{tr('اختبار حقيقي واحد لكل محرك تختاره؛ لا يرسل ملفات المشروع.','One real account check per selected engine; no project files sent.')}</small>{['codex','claude','antigravity'].map(id=><div key={id}><button disabled={busy} onClick={()=>void serial(async()=>{if(!confirm(tr('الموافقة على اختبار الاتصال واستخدام طلب واحد؟','Approve one account connection request?')))return;const result=await p.onRunJob('ai_connection_doctor',{provider:id,approved:true});setConnections(old=>({...old,[id]:result?.ready?'verified':result?.status||'failed'}));})}>{id}</button> <small>{connections[id]||tr('لم يُختبر','Not checked')}</small></div>)}</details>
  {autopilot&&<label><input type="checkbox" checked={autoRender} disabled={busy} onChange={e=>setAutoRender(e.target.checked)}/>{tr('متابعة الرندر تلقائياً بعد الفحص والموافقة','Continue to render after preflight and approval')}</label>}
  {provider!=='local-deterministic'&&<label><input type="checkbox" checked={smartQuestions} disabled={busy} onChange={e=>setSmartQuestions(e.target.checked)}/>{tr('استفسار إبداعي ذكي (طلب إضافي للمحرك)','AI creative clarification (one additional request)')}</label>}
  {(task==='raw'||task==='edit')&&<label className="check-row"><input type="checkbox" checked={therapy} disabled={busy} onChange={e=>{setTherapy(e.target.checked);clear();}}/>{tr('حماية التوقيت والخصوصية العلاجية','Protect therapeutic timing and privacy')}</label>}
  {task==='idea'&&<label>{tr('مقاس الفيديو','Video format')}<select value={preset} disabled={busy} onChange={e=>{setPreset(e.target.value);clear();}}>{['landscape','portrait','square','uhd','draft'].map(x=><option key={x}>{x}</option>)}</select></label>}
  {task==='motion'&&<><label><input type="checkbox" checked={variants} disabled={busy} onChange={e=>setVariants(e.target.checked)}/>{tr('إنشاء بديل ومقارنته تلقائياً','Generate and compare an alternative')}</label>{variants&&<label><input type="checkbox" checked={cloudVariant} disabled={busy} onChange={e=>setCloudVariant(e.target.checked)}/>{tr('مقارنة بصرية اختيارية عبر Codex','Optional Codex visual comparison')}</label>}<label>{tr('مدة المشهد بالثواني','Scene seconds')}<input type="number" min={2} max={20} value={seconds} disabled={busy} onChange={e=>{setSeconds(Math.max(2,Math.min(20,+e.target.value||2)));clear();}}/></label><label>{tr('موضع الإدراج','Timeline start')}<input type="number" min={0} step={.1} value={start} disabled={busy||replace} onChange={e=>{setStart(Math.max(0,+e.target.value||0));clear();}}/></label>{p.layer?.engineMetadata?.templateId==='original-scene-v1'&&<label><input type="checkbox" checked={replace} disabled={busy} onChange={e=>{setReplace(e.target.checked);clear();}}/>{tr('استبدال مشهد الموشن المحدد','Replace selected motion scene')}</label>}</>}
  <details><summary>{tr('هوية بصرية وتفضيلاتي','Brand palette and preferences')}</summary><button disabled={busy} onClick={()=>void serial(async()=>{const rows=await p.onRunJob('brand_kit_list',{});if(Array.isArray(rows))setBrands(rows);})}>{tr('تحميل هويات المشاريع','Load brand kits')}</button><label>{tr('لوحة الألوان (الموشن والبرومبت الخارجي)','Palette (motion and external planning)')}<select disabled={busy} value={brandId} onChange={e=>{setBrandId(e.target.value);clear();}}><option value=''>{tr('بدون هوية محددة','No specific brand')}</option>{brands.filter(b=>brandPalette(b)).map(b=><option key={b.id} value={b.id}>{b.name}</option>)}</select></label><small>{tr('يحفظ المقاس وخيارات الموسيقى والمؤثرات فقط على الجهاز؛ لا يحفظ المحادثة أو الملفات.','Stores only format, music and effects locally, not chats or files.')}</small><button disabled={busy} onClick={()=>{try{preferenceStore(localStorage,memoryKey,{preset,music,sfx});say(tr('حُفظت التفضيلات.','Preferences saved.'));}catch{say(tr('تعذر الحفظ.','Could not save preferences.'));}}}>{tr('حفظ تفضيلاتي','Save preferences')}</button><button disabled={busy} onClick={()=>{try{const v=preferenceStore(localStorage,memoryKey);if(v){setPreset(v.preset);setMusic(v.music);setSfx(v.sfx);clear();say(tr('استُعيدت التفضيلات.','Preferences restored.'));}}catch{say(tr('تعذر الاسترجاع.','Could not restore preferences.'));}}}>{tr('استرجاع','Restore')}</button><button disabled={busy} onClick={()=>{try{preferenceStore(localStorage,memoryKey,null);}catch{}say(tr('تم طلب مسح التفضيلات المحلية.','Local preferences cleared if storage is available.'));}}>{tr('مسح','Clear')}</button></details>
  </details>
  {artifact&&!valid&&<small>{tr('تغير المشروع؛ أعد التخطيط قبل التطبيق.','Project changed; re-plan before applying.')}</small>}
  {artifact?.type==='retake'&&<><video controls src={artifact.result.media.url} style={{width:'100%',maxHeight:240}}/><button disabled={busy||!valid} onClick={()=>{if(!confirm(tr('استبدال الصورة فقط؟ يمكنك التراجع.','Replace the visual only? Undo is available.')))return;try{const next=replaceRenderedClip(p.project,artifact.clipId,artifact.result);p.onApply(next,artifact.result.media);clear();say(tr('تم استبدال المشهد مع الحفاظ على الصوت والتوقيت.','Visual replaced; audio and timing retained.'));}catch(e){say(String(e));}}}>{tr('استبدال المشهد','Replace visual')}</button></>}
  {artifact?.type==='motion'&&<><video controls src={artifact.result.media.url} style={{width:'100%',maxHeight:240}}/>{artifact.alternative?.media&&<><small>{tr('بديل تصميم','Alternative design')}</small><video controls src={artifact.alternative.media.url} style={{width:'100%',maxHeight:240}}/><button disabled={busy||!valid} onClick={()=>setArtifact({...artifact,result:artifact.alternative,alternative:artifact.result})}>{tr('اختيار البديل','Choose alternative')}</button></>}<button disabled={busy||!valid} onClick={()=>{p.onInsert(artifact.result,artifact.at,artifact.replaceId);clear();say(tr('أُدرج المشهد.','Scene inserted.'));}}>{tr('إدراج في التايم لاين','Insert into timeline')}</button></>}
  {artifact?.type==='edit'&&<><small>{artifact.plan.beforeDuration?.toFixed(2)}s → {artifact.plan.afterDuration?.toFixed(2)}s · {artifact.plan.commands?.length} {tr('تعديل','edits')}</small><details><summary>{tr('التعديلات المقترحة','Proposed edits')}</summary>{artifact.plan.commands?.map((c:any,i:number)=><p key={i}>{Object.entries(c).map(([k,v])=>k+': '+String(v)).join(' · ')}</p>)}</details><button disabled={busy||!valid} onClick={()=>void serial(async()=>{if(!confirm(tr('تطبيق التعديلات؟ يمكنك التراجع.','Apply edits? Undo is available.')))return;const r=await p.onRunJob('creative_apply',{project:p.project,plan:artifact.plan,approved:true});if(r?.project){p.onApply(r.project);clear();say(tr('تم تطبيق التعديلات.','Edits applied.'));}})}>{tr('اعتماد وتطبيق التعديلات','Approve and apply edits')}</button></>}
  {artifact?.type==='production'&&<div className="mini-card" aria-label="Creative storyboard"><strong>{tr('خطة المشاهد','Storyboard')}</strong>{artifact.plan.scenes.map((s:any,i:number)=><details key={i}><summary>{i+1}. {s.title} · {s.duration}s</summary><p>{s.narration||s.items?.join(' · ')}</p><small>{s.route}</small>{task==='idea'&&<button disabled={busy||!valid} onClick={()=>{setRevision(i);setClarification('');say(tr('ما التعديل الذي تريده في المشهد ','What should change in scene ')+(i+1)+'؟');}}>{tr('تعديل هذا المشهد بالمحادثة','Revise this scene in chat')}</button>}</details>)}
   <label><input type="checkbox" checked={music} disabled={busy} onChange={e=>{setMusic(e.target.checked);setCheck(null);}}/>{tr('موسيقى خلفية','Background music')}</label><label><input type="checkbox" checked={sfx} disabled={busy} onChange={e=>{setSfx(e.target.checked);setCheck(null);}}/>{tr('مؤثرات صوتية','Sound effects')}</label>
   {(music||sfx)&&<label><input type="checkbox" checked={paid} disabled={busy} onChange={e=>{setPaid(e.target.checked);setCheck(null);}}/>ElevenLabs {tr('توليد مدفوع اختياري','optional paid generation')}</label>}
   {task==='idea'&&<><button disabled={busy} onClick={()=>void serial(async()=>{if(!confirm(tr('الاتصال بمكتبة أصوات حساب ElevenLabs؟','Connect to your ElevenLabs voice library?')))return;const r=await p.onRunJob('eleven_voice_library',{});if(r?.voices)setVoices(r.voices);})}>{tr('تحميل أصوات حسابي','Load account voices')}</button><label>{tr('التعليق الصوتي','Narration voice')}<select value={voice} disabled={busy} onChange={e=>{setVoice(e.target.value);setCheck(null);}}><option value="">{tr('بدون تعليق مولد','No generated narration')}</option>{voices.map(v=><option key={v.id} value={v.id}>{v.name}</option>)}</select></label></>}
   <label><input type="checkbox" checked={quality} disabled={busy} onChange={e=>{setQuality(e.target.checked);setCheck(null);}}/>{tr('فحص وإصلاح محلي للتصميم (حتى مشهدين)','Local design review and repair (up to two scenes)')}</label>
   {quality&&!(task==='raw'&&therapy)&&<label><input type="checkbox" checked={cloudQuality} disabled={busy} onChange={e=>{setCloudQuality(e.target.checked);setCheck(null);}}/>{tr('مراجعة بصرية متقدمة عبر Codex (حتى 8 طلبات، مشهدان)','Advanced Codex visual review (up to 8 calls, 2 scenes)')}</label>}
   <button aria-label="Creative preflight" disabled={busy||!valid} onClick={()=>void preflight()}>{tr('فحص الجاهزية','Check readiness')}</button>
   {check&&<><small data-creative-ready={String(check.ready)}>{check.ready?tr('جاهز','Ready'):tr('متطلبات ناقصة','Missing requirements')} · {check.estimatedSeconds}s</small>{[...(check.issues||[]),...(check.scenes||[]).flatMap((s:any)=>s.errors.map((e:string)=>s.scene+': '+e))].map((x:any,i:number)=><p key={i}>{x}</p>)}</>}
   <button disabled={busy||!valid||!check?.ready} onClick={()=>void execute()}>{tr('إنتاج الفيديو والرندر','Produce and render video')}</button>
  </div>}
 </section>;
}
