import {app,BrowserWindow,dialog,ipcMain,protocol,net,shell} from 'electron';
import {spawn,execFile} from 'node:child_process';
import {randomUUID} from 'node:crypto';
import {readFile,writeFile,mkdir} from 'node:fs/promises';
import path from 'node:path';
import {pathToFileURL} from 'node:url';
protocol.registerSchemesAsPrivileged([{scheme:'studio-media',privileges:{standard:true,secure:true,supportFetchAPI:true,stream:true}}]);
let win:BrowserWindow|null=null;let active:any=null;
const media=new Map<string,string>();const allowed=new Set<string>();
const operations=new Set(['probe','inventory','render','motion','analyze','plan','reference','review','effect','voice','transcribe','comfy','blender','hyperframes','remotion','openmontage','weftcut','mcp_list','mcp_call','project_save','project_list','project_load','eleven_login','neural','install','preview','template','batch','prepare','story_draft','story_produce']);
const mediaKeys=['path','source','output','workflow','folder','executable','music','subtitles'];
function register(p:string){const absolute=path.resolve(p);allowed.add(absolute);const id=randomUUID();media.set(id,absolute);return {path:absolute,name:path.basename(absolute),url:'studio-media://asset/'+id};}
function verify(v:any,depth=0){if(depth>15)throw Error('Request nesting too deep');if(!v||typeof v!=='object')return;if(Array.isArray(v)){for(const x of v)verify(x,depth+1);return;}for(const [k,x] of Object.entries(v)){if(mediaKeys.includes(k)&&typeof x==='string'&&x){if(!allowed.has(path.resolve(x)))throw Error('Select file through the native dialog first: '+k);}else verify(x,depth+1);}}
function worker(op:string,data:any){if(active)throw Error('Another operation is running');if(!operations.has(op))throw Error('Unknown operation');verify(data);
 const id=randomUUID();const dev=!app.isPackaged;const root=dev?path.join(app.getAppPath(),'backend'):path.join(process.resourcesPath,'backend');const executable=dev?(process.platform==='win32'?'py':'python3'):path.join(root,process.platform==='win32'?'worker.exe':'worker');const args=dev?[...(process.platform==='win32'?['-3.12']:[]),path.join(root,'worker.py')]:[];
 return new Promise((resolve,reject)=>{const p=spawn(executable,args,{cwd:app.getPath('userData'),windowsHide:true,stdio:['pipe','pipe','pipe'],env:{...process.env,PATH:[...(app.isPackaged?[path.join(root,'ffmpeg')]:[]),process.env.PATH||''].join(path.delimiter),PYTHONUTF8:'1',MANARAH_DB:path.join(app.getPath('userData'),'projects.sqlite')}});active={id,p,op};let stdout='',stderr='',pending='';let stopped=false;p.stdout.setEncoding('utf8');p.stderr.setEncoding('utf8');
 const emit=(text:string)=>win?.webContents.send('job:progress',{id,op,text});
 p.stdout.on('data',b=>{stdout+=b.toString();if(stdout.length>8_000_000){stopped=true;p.kill();}});
 p.stderr.on('data',b=>{const s=b.toString();stderr=(stderr+s).slice(-6000);pending+=s;let i;while((i=pending.indexOf('\n'))>=0){emit(pending.slice(0,i));pending=pending.slice(i+1);}if(pending.length>4000){emit(pending);pending='';}});
 p.on('error',e=>{active=null;reject(e);});p.on('close',code=>{active=null;if(stopped||code!==0){reject(Error(stderr||'Worker stopped ('+code+')'));return;}try{const r=JSON.parse(stdout);if(!r.ok)throw Error(r.error);const value=r.value;if(value?.output&&typeof value.output==='string'&&allowed.has(path.resolve(value.output)))value.media=register(value.output);resolve(value);}catch(e){reject(e);}});
 p.stdin.on('error',()=>{});p.stdin.end(JSON.stringify({op,data}));emit('Started '+op);});
}
async function cancel(){if(!active)return false;const p=active.p;if(process.platform==='win32'&&p.pid)await new Promise<void>(r=>execFile('taskkill',['/pid',String(p.pid),'/T','/F'],()=>r()));else p.kill('SIGTERM');return true;}
function setup(){
 protocol.handle('studio-media',req=>{const u=new URL(req.url);const f=media.get(u.pathname.slice(1));if(!f||u.host!=='asset')return new Response('Not found',{status:404});return net.fetch(pathToFileURL(f).toString(),{headers:req.headers});});
 ipcMain.handle('pick',async(_,kind:string)=>{const filters=kind==='video'?[{name:'Video',extensions:['mp4','mov','webm','mkv','avi']}]:kind==='audio'?[{name:'Audio',extensions:['mp3','wav','aac','m4a','flac','ogg']}]:kind==='overlay'?[{name:'Visual media',extensions:['png','jpg','jpeg','webp','mp4','mov','webm']}]:kind==='json'?[{name:'JSON',extensions:['json']}]:kind==='blend'?[{name:'Blender',extensions:['blend']}]:kind==='srt'?[{name:'Subtitles',extensions:['srt']}]:kind==='exe'?[{name:'Executable',extensions:['exe']}]:undefined;const result=await dialog.showOpenDialog(win!,{properties:kind==='folder'?['openDirectory']:kind==='video'?['openFile','multiSelections']:['openFile'],filters});return result.canceled?[]:result.filePaths.map(register);});
 ipcMain.handle('output',async(_,kind:string)=>{const ext=['mp4','mp3','srt','json'].includes(kind)?kind:'mp4';const r=await dialog.showSaveDialog(win!,{defaultPath:'manarah-export.'+ext,filters:[{name:ext.toUpperCase(),extensions:[ext]}]});if(r.canceled||!r.filePath)return null;allowed.add(path.resolve(r.filePath));return r.filePath;});
 ipcMain.handle('run',async(_,op,data)=>{if(op==='preview'){const dir=path.join(app.getPath('userData'),'previews');await mkdir(dir,{recursive:true});const output=path.join(dir,randomUUID()+'.mp4');allowed.add(output);return worker(op,{project:data.project,output});}return worker(op,data);});
 ipcMain.handle('cancel',()=>cancel());
 ipcMain.handle('reopen-project-media',async(_,paths:unknown)=>{if(!Array.isArray(paths)||paths.length>500||paths.some(x=>typeof x!=='string'))throw Error('Invalid media list');const c=await dialog.showMessageBox(win!,{type:'question',buttons:['Cancel','Allow'],defaultId:0,cancelId:0,message:'Allow access to the local media referenced in this saved project?',detail:paths.join('\n').slice(0,3000)});return c.response===1?paths.map(register):[];});
 ipcMain.handle('reveal',(_,p:string)=>{if(!allowed.has(path.resolve(p)))throw Error('File not authorized');shell.showItemInFolder(p);});
}
function create(){win=new BrowserWindow({width:1440,height:900,minWidth:1080,minHeight:720,backgroundColor:'#10131d',title:'Manarah AI Video Studio PRO',webPreferences:{preload:path.join(__dirname,'preload.cjs'),contextIsolation:true,nodeIntegration:false,sandbox:true}});win.webContents.setWindowOpenHandler(()=>({action:'deny'}));win.webContents.on('will-navigate',e=>e.preventDefault());win.loadFile(path.join(__dirname,'index.html'));win.on('closed',()=>{win=null;});}
app.whenReady().then(()=>{setup();create();app.on('activate',()=>{if(!win)create();});});app.on('before-quit',()=>{void cancel();});app.on('window-all-closed',()=>{if(process.platform!=='darwin')app.quit();});
