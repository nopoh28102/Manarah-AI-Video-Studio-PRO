import {spawn,spawnSync} from 'node:child_process';
import {mkdtempSync,mkdirSync,rmSync,existsSync} from 'node:fs';
import {tmpdir} from 'node:os';
import path from 'node:path';
const root=mkdtempSync(path.join(tmpdir(),'manarah-media-test-'));const src=path.join(root,'input.mp4');const out=path.join(root,'output.mp4');const userdata=path.join(root,'profile');mkdirSync(userdata);
const fixture=spawnSync('ffmpeg',['-v','error','-f','lavfi','-i','testsrc2=s=320x240:r=30:d=2','-f','lavfi','-i','sine=frequency=440:duration=2','-c:v','libx264','-pix_fmt','yuv420p','-c:a','aac',src],{encoding:'utf8'});
if(fixture.status!==0){console.error(fixture.stderr);rmSync(root,{recursive:true,force:true});process.exit(1);}
const exe=path.resolve('release','win-unpacked','Manarah AI Video Studio PRO.exe');
if(!existsSync(exe)){console.error('Packaged exe missing');rmSync(root,{recursive:true,force:true});process.exit(1);}
const env={...process.env,MANARAH_SMOKE_INPUT:src,MANARAH_SMOKE_OUTPUT:out,MANARAH_SMOKE_USERDATA:userdata};delete env.ELECTRON_RUN_AS_NODE;
const child=spawn(exe,['--media-smoke-test'],{stdio:'inherit',windowsHide:true,env});
const timer=setTimeout(()=>{child.kill();process.exitCode=1;},105000);
child.on('exit',code=>{clearTimeout(timer);const verified=existsSync(out)&&spawnSync('ffprobe',['-v','error','-show_format',out],{encoding:'utf8'}).status===0;process.exitCode=code===0&&verified?0:1;try{rmSync(root,{recursive:true,force:true,maxRetries:3,retryDelay:200});}catch(e){console.warn(e.message);}});
child.on('error',e=>{clearTimeout(timer);console.error(e);process.exitCode=1;});
