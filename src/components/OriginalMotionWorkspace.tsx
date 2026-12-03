import React,{useState} from 'react';
import type {ProjectV2,Lang,Layer} from '../types/studio';
type Props={project:ProjectV2;lang:Lang;busy:boolean;layer?:Layer;onRunJob:<T=any>(op:string,data:any,onDone?:(r:T)=>void)=>Promise<T|undefined>;onInsert:(r:any,start:number,replaceId?:string)=>void};
export default function OriginalMotionWorkspace(p:Props){
 const tr=(a:string,e:string)=>p.lang==='ar'?a:e;
 const [title,setTitle]=useState(''),[points,setPoints]=useState(''),[seconds,setSeconds]=useState(5),[start,setStart]=useState(0);
 const [provider,setProvider]=useState('local-deterministic'),[model,setModel]=useState(''),[json,setJson]=useState('');
 const [replaceId,setReplaceId]=useState<string|undefined>();
 const [preview,setPreview]=useState<any>(null);
 const [renderedJson,setRenderedJson]=useState('');
 const [renderedProject,setRenderedProject]=useState('');
 const replaceScene=p.layer?.engineMetadata?.templateId==='original-scene-v1'?p.layer.engineMetadata.editableProps?.scene:null;
 const load=(s:any)=>{setJson(JSON.stringify(s,null,2));setPreview(null);};
 const reset=()=>{setReplaceId(undefined);setPreview(null);};
 return <div className="card-section">
 <div className="sec-title">{tr('مصمم موشن أصلي — عناصر ومنحنيات زمنية','Original Motion — elements & keyframes')}</div>
 <small>{tr('مشاهد JSON قابلة للتحرير والرندر، دون تشغيل أكواد مولدة.','Editable declarative scenes; no AI-generated executable code.')}</small>
 <input value={title} maxLength={1500} placeholder={tr('عنوان أو وصف المشهد','Title or scene brief')} onChange={e=>setTitle(e.target.value)}/>
 <textarea value={points} placeholder={tr('النقاط التوضيحية — حتى أربعة أسطر','Up to four points, one per line')} onChange={e=>setPoints(e.target.value)}/>
 <label>{tr('مدة المشهد','Duration')}<input type="number" min={2} max={20} value={seconds} onChange={e=>setSeconds(Math.max(2,Math.min(20,+e.target.value||2)))}/></label>
 <select value={provider} disabled={p.busy} onChange={e=>setProvider(e.target.value)}><option value="local-deterministic">Local</option><option value="ollama">Ollama</option><option value="codex">Codex</option><option value="claude">Claude</option><option value="antigravity">Antigravity</option></select>
 {provider==='ollama'&&<input value={model} onChange={e=>setModel(e.target.value)} placeholder="Local Ollama model"/>}
 <button disabled={p.busy||!title.trim()||(provider==='ollama'&&!model.trim())} onClick={()=>{if(!['ollama','local-deterministic'].includes(provider)&&!confirm('Send the public motion brief to the selected agent?'))return;reset();const local=provider==='local-deterministic';void p.onRunJob(local?'original_motion_starter':'original_motion_plan',local?{title,points:points.split('\n').filter(Boolean).slice(0,4),preset:p.project.preset,duration:seconds}:{brief:title+'\n'+points,preset:p.project.preset,duration:seconds,provider,model},load);}}>{tr('إنشاء التصميم','Compose design')}</button>
 {replaceScene&&<button disabled={p.busy||p.layer?.locked} onClick={()=>{load(replaceScene);setReplaceId(p.layer!.id);setStart(p.layer!.start);}}>{tr('تعديل المشهد المحدد دون إعادة بناء الفيديو','Retake selected motion layer')}</button>}
 {json&&<><textarea rows={12} value={json} spellCheck={false} disabled={p.busy} onChange={e=>{setJson(e.target.value);setPreview(null);}}/>
 <button disabled={p.busy} onClick={()=>{let scene;try{scene=JSON.parse(json);}catch{alert('Invalid scene JSON');return;}setPreview(null);void p.onRunJob('original_motion_render',{scene},(r:any)=>{setPreview(r);setRenderedJson(json);setRenderedProject(JSON.stringify(p.project));});}}>{tr('رندر ومعاينة التصميم','Render & preview')}</button></>}
 {preview?.media&&<><video controls preload="metadata" src={preview.media.url} style={{width:'100%',maxHeight:200}}/>
 <label>{tr('موضع المشهد بالثواني','Timeline start (seconds)')}<input type="number" min={0} step={.1} value={start} disabled={p.busy||!!replaceId} onChange={e=>setStart(Math.max(0,+e.target.value||0))}/></label>
 <button disabled={p.busy||json!==renderedJson||renderedProject!==JSON.stringify(p.project)} onClick={()=>{p.onInsert(preview,start,replaceId);setPreview(null);}}>{replaceId?tr('استبدال المشهد فقط','Replace only this layer'):tr('إدراج التصميم','Insert motion scene')}</button></>}
 </div>;
}