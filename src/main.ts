import {app,BrowserWindow,dialog,ipcMain,protocol,net,shell,safeStorage,Menu} from 'electron';
import {spawn,execFile} from 'node:child_process';
import {randomUUID,createHash} from 'node:crypto';
import {readFile,writeFile,mkdir,stat,readdir,unlink} from 'node:fs/promises';
import {readFileSync,writeFileSync,renameSync,mkdirSync,unlinkSync,realpathSync,existsSync} from 'node:fs';
import path from 'node:path';
import {localMediaResponse} from './local-media.mjs';
protocol.registerSchemesAsPrivileged([{scheme:'studio-media',privileges:{standard:true,secure:true,supportFetchAPI:true,stream:true}}]);
let win:BrowserWindow|null=null;let active:any=null;
type JobRecord={id:string;op:string;state:string;started:number;ended?:number};
let jobs:JobRecord[]=[];let voiceKey='';const storage=(name:string)=>path.join(app.getPath('userData'),name);
function persistJobs(){try{const f=storage('jobs.json');writeFileSync(f+'.tmp',JSON.stringify(jobs.slice(-200)));renameSync(f+'.tmp',f);}catch(e){console.error('Job history write failed',e);}}
function finish(id:string,state:string){const j=jobs.find(x=>x.id===id);if(j&&j.state==='running'){j.state=state;j.ended=Date.now();persistJobs();}win?.webContents.send('job:history',jobs);}
function loadLocalState(){mkdirSync(app.getPath('userData'),{recursive:true});try{jobs=JSON.parse(readFileSync(storage('jobs.json'),'utf8'));if(!Array.isArray(jobs))jobs=[];for(const j of jobs)if(j.state==='running'){j.state='interrupted';j.ended=Date.now();}persistJobs();}catch{jobs=[];}try{if(safeStorage.isEncryptionAvailable())voiceKey=safeStorage.decryptString(readFileSync(storage('elevenlabs.enc')));}catch{voiceKey='';}}
const media=new Map<string,string>();const allowed=new Set<string>();
const operations=new Set(['probe','inventory','render','motion','analyze','plan','reference','review','effect','voice','transcribe','comfy','blender','hyperframes','remotion','openmontage','weftcut','mcp_list','mcp_call','project_save','project_list','project_load','eleven_login','neural','install','preview','template','batch','prepare','story_draft','story_produce','character_animate','character_generate','character_profile_save','character_profile_list','captions_read','captions_save','captions_retime','captions_project','audio_measure','audio_master','encoders','encode','speech_status','speech_install','shorts_candidates','shorts_export','project_manifest_write','project_manifest_read','project_versions','project_version_load','engine_setup','semantic_context','team_plan','quality_repair','mesh_generate','mesh_render','muse_lipsync','production_readiness','artistic_review']);
const mediaKeys=['path','source','output','workflow','folder','executable','music','subtitles','reference','expression','audio'];
const previewOps=new Set(['preview']);
function pathKey(p:string){const absolute=path.resolve(p);return process.platform==='win32'?absolute.toLowerCase():absolute;}
function authorized(p:string){const key=pathKey(p);return [...allowed].some(v=>pathKey(v)===key);}
function sameExistingFile(a:string,b:string){try{return pathKey(realpathSync(a))===pathKey(realpathSync(b));}catch{return false;}}
function register(p:string){const absolute=path.resolve(p);allowed.add(absolute);const id=randomUUID();media.set(id,absolute);return {path:absolute,name:path.basename(absolute),url:'studio-media://asset/'+id};}
function verify(v:any,depth=0){if(depth>15)throw Error('Request nesting too deep');if(!v||typeof v!=='object')return;if(Array.isArray(v)){for(const x of v)verify(x,depth+1);return;}for(const [k,x] of Object.entries(v)){if(mediaKeys.includes(k)&&typeof x==='string'&&x){if(!authorized(x))throw Error('Select file through the native dialog first: '+k);}else verify(x,depth+1);}}
function worker(op:string,data:any){if(active)throw Error('Another operation is running');if(!operations.has(op))throw Error('Unknown operation');verify(data);
 const id=randomUUID();const dev=!app.isPackaged;const root=dev?path.join(app.getAppPath(),'backend'):path.join(process.resourcesPath,'backend');const executable=dev?(process.platform==='win32'?'py':'python3'):path.join(root,process.platform==='win32'?'worker.exe':'worker');const args=dev?[...(process.platform==='win32'?['-3.12']:[]),path.join(root,'worker.py')]:[];
 return new Promise((resolve,reject)=>{const p=spawn(executable,args,{cwd:app.getPath('userData'),windowsHide:true,stdio:['pipe','pipe','pipe'],env:{...process.env,PATH:[...(app.isPackaged?[path.join(root,'ffmpeg')]:[]),process.env.PATH||''].join(path.delimiter),...(voiceKey&&['voice','story_produce'].includes(op)?{ELEVENLABS_API_KEY:voiceKey}:{}),MANARAH_ENGINE_SETUP:app.isPackaged?path.join(root,'setup-engines.ps1'):path.join(app.getAppPath(),'build','setup-engines.ps1'),MANARAH_STT_RUNNER:path.join(root,'stt_runner.py'),PYTHONUTF8:'1',MANARAH_DB:path.join(app.getPath('userData'),'projects.sqlite')}});active={id,p,op};jobs.push({id,op,state:'running',started:Date.now()});jobs=jobs.slice(-200);persistJobs();win?.webContents.send('job:history',jobs);let stdout='',stderr='',pending='';let stopped=false;p.stdout.setEncoding('utf8');p.stderr.setEncoding('utf8');
 const emit=(text:string)=>win?.webContents.send('job:progress',{id,op,text});
 p.stdout.on('data',b=>{stdout+=b.toString();if(stdout.length>8_000_000){stopped=true;p.kill();}});
 p.stderr.on('data',b=>{const s=b.toString();stderr=(stderr+s).slice(-6000);pending+=s;let i;while((i=pending.indexOf('\n'))>=0){emit(pending.slice(0,i));pending=pending.slice(i+1);}if(pending.length>4000){emit(pending);pending='';}});
 p.on('error',e=>{active=null;finish(id,'failed');reject(e);});p.on('close',code=>{active=null;if(stopped||code!==0){finish(id,'failed');reject(Error(stderr||'Worker stopped ('+code+')'));return;}try{const r=JSON.parse(stdout);if(!r.ok)throw Error(r.error);const value=r.value;if(value?.output&&typeof value.output==='string'){const requested=typeof data?.output==='string'?data.output:null;if(requested&&authorized(requested)&&existsSync(requested)){/* The trusted worker receives this exact output destination; use the authorized requested path, not its platform-normalized response. */value.output=requested;value.media=register(requested);}else if(authorized(value.output)&&existsSync(value.output))value.media=register(value.output);}finish(id,'completed');resolve(value);}catch(e){finish(id,'failed');reject(e);}});
 p.stdin.on('error',()=>{});p.stdin.end(JSON.stringify({op,data}));emit('Started '+op);});
}
async function cancel(){if(!active)return false;finish(active.id,'cancelled');const p=active.p;if(process.platform==='win32'&&p.pid)await new Promise<void>(r=>execFile('taskkill',['/pid',String(p.pid),'/T','/F'],()=>r()));else p.kill('SIGTERM');return true;}
async function cachedPreview(project:any){
 if(active)throw Error('Another operation is running');
 verify(project);
 if(!Array.isArray(project?.clips)||!project.clips.length)throw Error('Import video first');
 const paths=[...project.clips.map((c:any)=>c.path),...(project.layers||[]).map((l:any)=>l.path),project.music,project.subtitles].filter(Boolean);
 const fingerprints=[];for(const p of [...new Set<string>(paths)]){const s=await stat(p);fingerprints.push([p,s.size,s.mtimeMs]);}
 const id=createHash('sha256').update(JSON.stringify([app.getVersion(),project,fingerprints])).digest('hex');
 const dir=path.join(app.getPath('userData'),'previews');await mkdir(dir,{recursive:true});
 const output=path.join(dir,id+'.mp4');allowed.add(output);
 try{const s=await stat(output);if(s.size>0){const checked:any=await worker('probe',{path:output});if(checked?.duration>0)return{output,duration:checked.duration,media:register(output),cached:true};}await unlink(output);}catch(e:any){if(e?.code!=='ENOENT'){try{await unlink(output);}catch{}}}
 const result=await worker('preview',{project,output});
 // Bound old preview disk use. Keep the current file and the newest eight.
 const entries=await readdir(dir,{withFileTypes:true});const old=[];
 for(const e of entries){if(e.isFile()&&/^[a-f0-9]{64}\.mp4$/.test(e.name)&&e.name!==path.basename(output)){const file=path.join(dir,e.name);try{const s=await stat(file);old.push({file,size:s.size,mtime:s.mtimeMs});}catch{}}}
 old.sort((a,b)=>b.mtime-a.mtime);let bytes=0;for(let i=0;i<old.length;i++){bytes+=old[i].size;if(i>=8||bytes>512*1024*1024){try{await unlink(old[i].file);}catch{}}}
 return result;
}
function setup(){
 protocol.handle('studio-media',req=>{const u=new URL(req.url);const f=media.get(u.pathname.slice(1));if(!f||u.host!=='asset')return new Response('Not found',{status:404});return localMediaResponse(f,req.method,req.headers.get('range'));});
 ipcMain.handle('pick',async(_,kind:string)=>{if(kind==='managed-remotion'){const folder=path.join(process.env.LOCALAPPDATA||app.getPath('userData'),'ManarahStudio','engines','remotion');if(!existsSync(path.join(folder,'node_modules','@remotion','cli','package.json')))throw Error('Install managed Remotion from engine settings first');return [register(folder)];}const filters=kind==='video'?[{name:'Video',extensions:['mp4','mov','webm','mkv','avi']}]:kind==='audio'?[{name:'Audio',extensions:['mp3','wav','aac','m4a','flac','ogg']}]:kind==='image'?[{name:'Images',extensions:['png','jpg','jpeg','webp','bmp']}]:kind==='overlay'?[{name:'Visual media',extensions:['png','jpg','jpeg','webp','mp4','mov','webm']}]:kind==='json'?[{name:'JSON',extensions:['json']}]:kind==='glb'?[{name:'3D model',extensions:['glb']}]:kind==='face'?[{name:'Face video or image',extensions:['mp4','mov','webm','png','jpg','jpeg']}]:kind==='blend'?[{name:'Blender',extensions:['blend']}]:kind==='srt'?[{name:'Subtitles',extensions:['srt']}]:kind==='exe'?[{name:'Executable',extensions:['exe']}]:undefined;const result=await dialog.showOpenDialog(win!,{properties:kind==='folder'?['openDirectory']:kind==='video'?['openFile','multiSelections']:['openFile'],filters});return result.canceled?[]:result.filePaths.map(register);});
 ipcMain.handle('output',async(_,kind:string)=>{const ext=['mp4','mp3','srt','json','glb'].includes(kind)?kind:'mp4';const r=await dialog.showSaveDialog(win!,{defaultPath:'manarah-export.'+ext,filters:[{name:ext.toUpperCase(),extensions:[ext]}]});if(r.canceled||!r.filePath)return null;allowed.add(path.resolve(r.filePath));return r.filePath;});
 ipcMain.handle('run',async(_,op,data)=>{if(op==='preview')return cachedPreview(data.project);return worker(op,data);});
 ipcMain.handle('cancel',()=>cancel());
 ipcMain.handle('history',()=>jobs);
 ipcMain.handle('autosave',async(_,data:any)=>{verify(data?.project);const raw=JSON.stringify(data);if(raw.length>2_000_000)throw Error('Recovery snapshot too large');const f=storage('recovery.json');await writeFile(f+'.tmp',raw,'utf8');renameSync(f+'.tmp',f);return true;});
 ipcMain.handle('recovery',async()=>{try{return JSON.parse(await readFile(storage('recovery.json'),'utf8'));}catch{return null;}});
 ipcMain.handle('clear-recovery',async()=>{try{await unlink(storage('recovery.json'));}catch(e:any){if(e.code!=='ENOENT')throw e;}return true;});
 ipcMain.handle('key-status',()=>({configured:!!voiceKey||!!process.env.ELEVENLABS_API_KEY,encrypted:safeStorage.isEncryptionAvailable()}));
 ipcMain.handle('set-voice-key',(_,key:string)=>{if(typeof key!=='string'||key.length>500||/[\r\n]/.test(key))throw Error('Invalid credential');if(!safeStorage.isEncryptionAvailable()||(process.platform==='linux'&&safeStorage.getSelectedStorageBackend()==='basic_text'))throw Error('Secure system key storage unavailable; use official CLI login');const f=storage('elevenlabs.enc');if(!key.trim()){voiceKey='';try{unlinkSync(f);}catch{}return true;}writeFileSync(f+'.tmp',safeStorage.encryptString(key.trim()));renameSync(f+'.tmp',f);voiceKey=key.trim();return true;});
 ipcMain.handle('reopen-project-media',async(_,paths:unknown)=>{if(!Array.isArray(paths)||paths.length>500||paths.some(x=>typeof x!=='string'))throw Error('Invalid media list');const c=await dialog.showMessageBox(win!,{type:'question',buttons:['Cancel','Allow'],defaultId:0,cancelId:0,message:'Allow access to the local media referenced in this saved project?',detail:paths.join('\n').slice(0,3000)});return c.response===1?paths.map(register):[];});
 ipcMain.handle('reveal',(_,p:string)=>{if(!authorized(p))throw Error('File not authorized');shell.showItemInFolder(p);});
}
function create(){win=new BrowserWindow({width:1440,height:900,minWidth:1080,minHeight:720,backgroundColor:'#10131d',title:'Manarah AI Video Studio PRO',webPreferences:{preload:path.join(__dirname,'preload.cjs'),contextIsolation:true,nodeIntegration:false,sandbox:true}});win.webContents.setWindowOpenHandler(()=>({action:'deny'}));win.webContents.on('will-navigate',e=>e.preventDefault());Menu.setApplicationMenu(null);win.loadFile(path.join(__dirname,'index.html'));win.on('closed',()=>{win=null;});}
// Dedicated test mode runs only when explicitly passed on the local command line.
if(process.argv.includes('--media-smoke-test')){
 const dir=process.env.MANARAH_SMOKE_USERDATA;if(dir&&path.isAbsolute(dir))app.setPath('userData',dir);
}
async function mediaSmoke(w:BrowserWindow){
 const source=process.env.MANARAH_SMOKE_INPUT,output=process.env.MANARAH_SMOKE_OUTPUT;
 if(!source||!output||!path.isAbsolute(source)||!path.isAbsolute(output))throw Error('Missing fixture paths');
 register(source);allowed.add(path.resolve(output));
 const input:any=await worker('probe',{path:source});if(input.duration<1)throw Error('Fixture too short');
 const project={clips:[{path:source,start:0,end:1}],layers:[],preset:'draft',title:'منارة',grade:false,clean_audio:false,music_volume:.12};
 const result:any=await worker('render',{project,output});
 if(!result?.review?.decoded||!result.media||Math.abs(result.duration-1)>.3)throw Error('Invalid render result: '+JSON.stringify({decoded:result?.review?.decoded,duration:result?.duration,media:!!result?.media,output:result?.output,requested:output,exists:existsSync(output)}));
 // Exercise the same media protocol used by the real renderer.
 const url=JSON.stringify(result.media.url);
 const playable=await w.webContents.executeJavaScript("new Promise(resolve=>{const v=document.createElement('video');v.muted=true;v.preload='auto';v.style.display='none';document.body.append(v);const done=ok=>{v.remove();resolve(ok)};v.addEventListener('loadeddata',()=>done(v.videoWidth===640&&v.videoHeight===360&&v.duration>.6),{once:true});v.addEventListener('error',()=>done(false),{once:true});setTimeout(()=>done(false),12000);v.src="+url+";v.load();})");
 if(!playable)throw Error('Packaged renderer failed to decode media protocol output');
 console.log('PACKAGED MEDIA SMOKE PASSED');
}
app.whenReady().then(()=>{loadLocalState();setup();create();if(process.argv.includes('--smoke-test')||process.argv.includes('--media-smoke-test')){
 const w=win!;w.webContents.once('did-finish-load',async()=>{try{
 const ok=await w.webContents.executeJavaScript("new Promise(r=>setTimeout(()=>r(!!document.querySelector('.app')&&!!window.studio&&!!document.querySelector('video, .screen')),1200))");
 if(!ok)throw Error('Renderer startup failed');const layout=await w.webContents.executeJavaScript("(()=>{const screen=document.querySelector('.screen'),focus=document.querySelector('[title=\"تكبير المعاينة\"]');return {screen:screen?.getBoundingClientRect().height,viewport:innerHeight,splitters:document.querySelectorAll('.splitter').length,focus:!!focus};})()");if(!layout.focus||layout.splitters!==3||layout.screen<layout.viewport*.35)throw Error('Dock layout smoke failed '+JSON.stringify(layout));if(process.argv.includes('--media-smoke-test'))await mediaSmoke(w);
 app.exit(0);}catch(e){console.error(e);app.exit(1);}});setTimeout(()=>app.exit(2),90000).unref();
 }app.on('activate',()=>{if(!win)create();});});app.on('before-quit',()=>{void cancel();});app.on('window-all-closed',()=>{if(process.platform!=='darwin')app.quit();});
