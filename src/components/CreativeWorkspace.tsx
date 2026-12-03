import React,{useState} from 'react';
import type {ProjectV2,Lang} from '../types/studio';
type Props={project:ProjectV2;lang:Lang;busy:boolean;onRunJob:<T=any>(op:string,data:any,onDone?:(r:T)=>void)=>Promise<T|undefined>;onApply:(p:ProjectV2)=>void;onSeek:(t:number)=>void};
export default function CreativeWorkspace(p:Props){
 const tr=(a:string,e:string)=>p.lang==='ar'?a:e;
 const [request,setRequest]=useState(''),[provider,setProvider]=useState('local-deterministic'),[model]=useState('');
 const [therapy,setTherapy]=useState(true),[index,setIndex]=useState<any>(null),[indexKey,setIndexKey]=useState('');
 const [query,setQuery]=useState(''),[matches,setMatches]=useState<any[]>([]),[plan,setPlan]=useState<any>(null),[planKey,setPlanKey]=useState('');
 const [vision,setVision]=useState('');
 const [profile,setProfile]=useState<any>(null);
 const [cache,setCache]=useState<any>(null);
 const [gpu,setGpu]=useState<any>(null);
 const [comparison,setComparison]=useState<any>(null);
 const key=JSON.stringify(p.project);
 const current=indexKey===key?index:null;
 const valid=plan&&planKey===key;
 const reset=()=>{setPlan(null);setComparison(null);};
 return <div className="card-section">
 <div className="sec-title">{tr('استوديو منارة 3 — المونتاج بالمحادثة','Manarah 3 — Conversational Editing')}</div>
 <small>{tr('تغييرات حقيقية قابلة للتراجع، دون تعديل الملفات الأصلية.','Real undoable edits; original files remain unchanged.')}</small>
 <label className="check-row"><input type="checkbox" checked={p.project.renderCacheEnabled===true} disabled={p.busy} onChange={e=>{p.onApply({...p.project,renderCacheEnabled:e.target.checked});reset();}}/>{tr('كاش الرندر المحلي الاختياري (يحفظ نسخ اللقطات المعالجة على الجهاز)','Opt-in local render cache (stores processed clip copies on disk)')}</label>
 <button disabled={p.busy} onClick={()=>void p.onRunJob('gpu_compositor_status',{},setGpu)}>{tr('اختبار تركيب GPU','Test OpenCL GPU compositor')}</button>
 {gpu&&<small>{gpu.available?'OpenCL device passed':'CPU only: GPU probe failed'}</small>}
 <label className="check-row"><input type="checkbox" checked={p.project.gpuCompositingEnabled===true} disabled={p.busy} onChange={e=>{p.onApply({...p.project,gpuCompositingEnabled:e.target.checked});reset();}}/>{tr('تجربة تركيب GPU للطبقات الثابتة المدعومة','Try GPU compositing for supported static layers')}</label>
 <button disabled={p.busy} onClick={()=>void p.onRunJob('render_cache_status',{},setCache)}>{tr('حالة كاش الرندر','Render cache status')}</button>
 {cache&&<><small>{cache.files} files · {(cache.bytes/1048576).toFixed(1)} MB / 2048 MB</small><button disabled={p.busy} onClick={()=>{if(confirm('Delete all local processed clip cache files?'))void p.onRunJob('render_cache_status',{clear:true},setCache);}}>{tr('مسح الكاش','Clear cache')}</button></>}
 <label>{tr('المحرك','Provider')}<select disabled={p.busy} value={provider} onChange={e=>{setProvider(e.target.value);reset();}}><option value="local-deterministic">{tr('قواعد محلية','Offline commands')}</option><option value="collaborative">Claude → Antigravity → Codex</option><option value="collaborative-parallel">Claude + Antigravity (parallel) → Codex</option><option value="codex">Codex</option><option value="claude">Claude</option><option value="antigravity">Antigravity</option></select></label>
 <label className="check-row"><input type="checkbox" checked={therapy} disabled={p.busy} onChange={e=>{setTherapy(e.target.checked);reset();setIndex(null);}}/>{tr('حماية التوقيت العلاجي','Protect therapeutic timing')}</label>
 <label className="check-row"><input type="checkbox" checked={!!vision&&!therapy} disabled={p.busy||therapy} onChange={e=>{setVision(e.target.checked&&confirm('Send sampled frames to Codex? Uses account quota. No private or therapy recordings.')?'codex-vision':'');setIndex(null);setMatches([]);setComparison(null);}}/>{tr('رؤية Codex السحابية الاختيارية','Optional Codex cloud frame review')}</label>
 <button disabled={p.busy||!p.project.clips.length} onClick={()=>{setMatches([]);void p.onRunJob('creative_index',{project:p.project,therapy,model:therapy?'':vision},(r:any)=>{setIndex(r);setIndexKey(key);});}}>{tr('فهرسة الفيديو محلياً','Index video locally')}</button>
 {current&&<><small>{current.entries.length} {tr('عنصر زمني (لقطات، صمت، ترجمة)','temporal entries (shots, silence, captions)')}</small>
 <input value={query} onChange={e=>setQuery(e.target.value)} placeholder={tr('ابحث في محتوى الفيديو','Search video content')}/>
 <button disabled={p.busy||!query.trim()} onClick={()=>void p.onRunJob('creative_search',{index:current,query},(r:any)=>setMatches(r.matches))}>{tr('بحث','Search')}</button>
 {matches.map((r,i)=><button key={i} disabled={p.busy} onClick={()=>p.onSeek(r.start)}>{r.start.toFixed(1)}s · {r.kind} · {r.text}</button>)}</>}
 <button disabled={p.busy} onClick={()=>{if(confirm('Clear all local temporal index caches including caption excerpts?'))void p.onRunJob('creative_index_clear',{},()=>{setIndex(null);setMatches([]);});}}>{tr('مسح فهرس الفيديو المحلي','Clear local video index')}</button>
 {index&&!current&&<small>{tr('تغير المشروع؛ أعد الفهرسة','Project changed; rebuild index')}</small>}
 <textarea value={request} maxLength={1500} disabled={p.busy} onChange={e=>{setRequest(e.target.value);reset();}} placeholder={tr('مثال: اجعل الألوان سينمائية، عمودي، مستوى الموسيقى 10%، قسم 12.5','e.g. cinematic, vertical, music gain 10%, split 12.5')}/>
 {provider!=='local-deterministic'&&<small>{tr('يُرسل الطلب ومقتطفات مطابقة فقط إلى المحرك المختار؛ لا تستخدم بيانات حساسة.','Sends request and matching excerpts to selected provider; no sensitive data.')}</small>}
 <button disabled={p.busy||!request.trim()} onClick={()=>{if(provider!=='local-deterministic'&&!confirm('Send this edit request and matching transcript excerpts to the selected external agent?'))return;reset();void p.onRunJob('creative_plan',{project:p.project,request,provider,model,therapy,index:current||undefined},(r:any)=>{setPlan(r);setPlanKey(key);});}}>{tr('اقتراح التعديلات','Propose edits')}</button>
 {plan&&<div className="mini-card"><small>{plan.beforeDuration.toFixed(2)}s → {plan.afterDuration.toFixed(2)}s</small>
 {plan.commands.map((c:any,i:number)=><pre key={i} style={{whiteSpace:'pre-wrap'}}>{JSON.stringify(c,null,2)}</pre>)}
 <button disabled={p.busy||!valid} onClick={()=>{setComparison(null);void p.onRunJob('creative_preview',{project:p.project,plan,model:therapy?'':vision},setComparison);}}>{tr('رندر قبل وبعد (حتى دقيقتين)','Render before & after (up to 2 minutes)')}</button>
 {comparison&&valid&&<div className="mini-card">
 {comparison.candidates.map((c:any)=><div key={c.label}><strong>{c.label==='before'?tr('قبل','Before'):tr('بعد','After')}</strong><video controls preload="metadata" src={c.media?.url} style={{width:'100%',maxHeight:200}}/><small>{c.technical.width}×{c.technical.height} · {c.duration.toFixed(2)}s · LUFS: {c.technical.audio.input_i??'n/a'}</small><details><summary>{tr('الفترات السوداء والثابتة وقياسات الصوت','Technical measurements')}</summary><pre style={{whiteSpace:'pre-wrap'}}>{JSON.stringify(c.technical,null,2)}</pre></details></div>)}
 <small>{tr('اقتراح المراجعة وليس قراراً نهائياً','Review suggestion, not a final decision')}: {comparison.rating.choice} — {comparison.rating.reason}</small></div>}
 <button disabled={p.busy||!valid} onClick={()=>{if(confirm(tr('تطبيق التعديلات المحددة؟ يمكنك التراجع.','Apply these edits? Undo is available.')))void p.onRunJob('creative_apply',{project:p.project,plan,approved:true},(r:any)=>{p.onApply(r.project);reset();setProfile(null);});}}>{tr('اعتماد وتطبيق','Approve & apply')}</button>
 {!valid&&<small>{tr('الخطة قديمة؛ أعد التخطيط','Stale plan; re-plan')}</small>}</div>}
 <button disabled={p.busy} onClick={()=>void p.onRunJob('creative_preferences',{projectId:p.project.id},setProfile)}>{tr('ذاكرة التفضيلات المقبولة','Accepted edit preferences')}</button>
 {profile&&<><pre style={{whiteSpace:'pre-wrap'}}>{JSON.stringify(profile,null,2)}</pre><button disabled={p.busy} onClick={()=>{if(confirm('Clear this project edit preference history?'))void p.onRunJob('creative_preferences',{projectId:p.project.id,clear:true},setProfile);}}>{tr('مسح الذاكرة','Clear memory')}</button></>}
 </div>;
}