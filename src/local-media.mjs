import {createReadStream} from 'node:fs';
import {stat} from 'node:fs/promises';
import {Readable} from 'node:stream';
import path from 'node:path';
const mime={'.mp4':'video/mp4','.mov':'video/quicktime','.mkv':'video/x-matroska','.webm':'video/webm','.avi':'video/x-msvideo','.wav':'audio/wav','.mp3':'audio/mpeg','.m4a':'audio/mp4','.aac':'audio/aac','.flac':'audio/flac','.ogg':'audio/ogg','.png':'image/png','.jpg':'image/jpeg','.jpeg':'image/jpeg','.webp':'image/webp','.bmp':'image/bmp'};
export function byteRange(raw,size){
 if(raw===null||raw===undefined)return null;
 if(typeof raw!=='string'||!Number.isSafeInteger(size)||size<=0)return false;
 const m=/^bytes=(\d*)-(\d*)$/i.exec(raw.trim());if(!m||(!m[1]&&!m[2]))return false;
 let start,end;
 if(!m[1]){const n=Number(m[2]);if(!Number.isSafeInteger(n)||n<=0)return false;start=Math.max(0,size-n);end=size-1;}
 else{start=Number(m[1]);end=m[2]?Number(m[2]):size-1;if(!Number.isSafeInteger(start)||!Number.isSafeInteger(end)||start>=size||end<start)return false;end=Math.min(end,size-1);}
 return{start,end};
}
export async function localMediaResponse(file,method='GET',range=null){
 if(method!=='GET'&&method!=='HEAD')return new Response(null,{status:405,headers:{Allow:'GET, HEAD'}});
 const type=mime[path.extname(file).toLowerCase()];if(!type)return new Response(null,{status:415});
 let info;try{info=await stat(file);}catch{return new Response(null,{status:404});}if(!info.isFile())return new Response(null,{status:404});
 const size=info.size;const b=byteRange(range,size);
 const headers={'Content-Type':type,'Accept-Ranges':'bytes','Cache-Control':'no-store','X-Content-Type-Options':'nosniff'};
 if(b===false)return new Response(null,{status:416,headers:{...headers,'Content-Range':'bytes */'+size}});
 const start=b?b.start:0,end=b?b.end:size-1,length=b?end-start+1:size;
 const finalHeaders={...headers,'Content-Length':String(length),...(b?{'Content-Range':'bytes '+start+'-'+end+'/'+size}:{})};
 if(method==='HEAD'||length===0)return new Response(null,{status:b?206:200,headers:finalHeaders});
 const stream=createReadStream(file,{start,end,highWaterMark:256*1024});
 return new Response(Readable.toWeb(stream),{status:b?206:200,headers:finalHeaders});
}
