/** Timeline viewport math; visual ruler extent is independent of actual project duration. */
export const EMPTY_SECONDS=60;
export const clamp=(n,a,b)=>Math.max(a,Math.min(b,n));
export function geometry(duration,viewport,zoom=1){
  const total=Number.isFinite(duration)?Math.max(0,duration):0;
  const width=Math.max(1,viewport||1);
  const base=width/(total>0?Math.max(10,total):EMPTY_SECONDS);
  const scale=clamp(base*clamp(zoom,.25,16),.01,2400);
  const canvas=Math.max(width,Math.ceil((total||EMPTY_SECONDS)*scale+24));
  const extent=canvas/scale;
  return {scale,canvas,extent,seekLimit:total||extent,total};
}
export function tickStep(scale,minPixels=86){
  const desired=minPixels/Math.max(.000001,scale);
  const base=10**Math.floor(Math.log10(desired));
  for(const n of [1,2,5,10])if(n*base>=desired-1e-9)return n*base;
  return base*10;
}
export function rulerLabel(seconds,step){
  const digits=step<1?Math.min(3,Math.max(1,Math.ceil(-Math.log10(step)))):0;
  if(seconds<60)return seconds.toFixed(digits)+'s';
  const units=10**digits,whole=Math.round(seconds*units),s=(whole/units)%60;
  const m=Math.floor(whole/units/60),h=Math.floor(m/60);
  const rest=s.toFixed(digits).padStart(digits?3+digits:2,'0');
  return h?h+':'+String(m%60).padStart(2,'0')+':'+rest:m+':'+rest;
}
export function visibleTicks(g,scroll,viewport){
  const step=tickStep(g.scale);
  const start=Math.max(0,Math.floor(scroll/g.scale/step)-1);
  const end=Math.min(Math.floor(g.extent/step),Math.ceil((scroll+viewport)/g.scale/step)+1);
  const rows=[];
  for(let i=start;i<=end&&rows.length<250;i++){
    const sec=i*step;
    rows.push({sec,x:sec*g.scale,label:rulerLabel(sec,step)});
  }
  return rows;
}
export function pointerTime(clientX,left,scroll,g){
  return clamp((clientX-left+scroll)/g.scale,0,g.seekLimit);
}
export function snapPixels(time,points,scale,limit,pixels=6){
  let result=time,best=Math.min(pixels/scale,.2);
  for(const p of points){if(!Number.isFinite(p)||p<0||p>limit)continue;const d=Math.abs(p-time);if(d<=best){best=d;result=p}}
  return clamp(result,0,limit);
}
