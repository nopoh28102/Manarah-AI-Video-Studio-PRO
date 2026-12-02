import {spawn} from 'node:child_process';
import {createRequire} from 'node:module';
const require=createRequire(import.meta.url);
const electron=require('electron');
const env={...process.env};delete env.ELECTRON_RUN_AS_NODE;
const child=spawn(electron,['.','--smoke-test'],{stdio:'inherit',windowsHide:true,env});
const timer=setTimeout(()=>{child.kill();process.exitCode=1;},45000);
child.on('exit',code=>{clearTimeout(timer);process.exitCode=code===0?0:1;});
child.on('error',e=>{clearTimeout(timer);console.error(e);process.exitCode=1;});
