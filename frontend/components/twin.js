export function twin(container,data){
 const canvas=document.createElement('canvas');canvas.style.height='460px';canvas.setAttribute('aria-label','SUMO vehicle trajectory replay');
 const controls=document.createElement('div');controls.className='controls';
 const play=document.createElement('button');play.textContent='Play replay';play.type='button';
 const seek=document.createElement('input');seek.type='range';seek.min=0;seek.max=data.replay.length-1;seek.value=0;seek.style.flex='1';seek.setAttribute('aria-label','Simulation replay time');
 const clock=document.createElement('span');clock.className='note';controls.append(play,seek,clock);container.append(canvas,controls);
 let frame=0,playing=false,last=0,acc=0;
 const points=data.network_shapes.flatMap(e=>e.shape),xs=points.map(p=>p[0]),ys=points.map(p=>p[1]);
 const minx=Math.min(...xs),maxx=Math.max(...xs),miny=Math.min(...ys),maxy=Math.max(...ys);
 const colors={car:'#60a5fa',bike:'#2dd4bf',auto:'#f59e0b',truck:'#c084fc',bus:'#f87171'};
 function draw(){
  const w=canvas.clientWidth,h=460,dpr=devicePixelRatio||1;canvas.width=w*dpr;canvas.height=h*dpr;const c=canvas.getContext('2d');c.scale(dpr,dpr);
  const scale=Math.min((w-40)/Math.max(1,maxx-minx),(h-40)/Math.max(1,maxy-miny));
  const X=x=>w/2+(x-(minx+maxx)/2)*scale,Y=y=>h/2-(y-(miny+maxy)/2)*scale;
  c.lineCap='round';
  for(const e of data.network_shapes){c.strokeStyle=e.id.startsWith('svc_')?'#713f70':e.id.startsWith('rmp_')?'#164e63':'#263344';c.lineWidth=Math.max(2,e.lanes*3.2*scale);c.beginPath();e.shape.forEach(([x,y],i)=>i?c.lineTo(X(x),Y(y)):c.moveTo(X(x),Y(y)));c.stroke();}
  const r=data.replay[frame];
  for(const v of r.v){c.save();c.translate(X(v[1]),Y(v[2]));c.rotate((v[3]-90)*Math.PI/180);c.fillStyle=colors[v[4]]||'#2dd4bf';c.fillRect(-Math.max(2,2.2*scale),-Math.max(1,scale),Math.max(4,4.4*scale),Math.max(2,2*scale));c.restore();}
  for(const s of data.signal_positions||[]){const state=r.s[s.index];c.fillStyle='Gg'.includes(state)?'#34d399':state==='y'?'#fbbf24':'#f87171';c.beginPath();c.arc(X(s.point[0]),Y(s.point[1]),3,0,2*Math.PI);c.fill();}
  clock.textContent=`t = ${r.t}s · ${r.v.length} vehicles in network`;seek.value=frame;
 }
 play.onclick=()=>{if(frame>=data.replay.length-1)frame=0;playing=!playing;play.textContent=playing?'Pause replay':'Play replay';};
 seek.oninput=()=>{playing=false;play.textContent='Play replay';frame=Number(seek.value);draw();};
 function loop(t){if(!canvas.isConnected)return;if(playing){acc+=(t-last)/1000*5;while(acc>=1){acc--;frame=Math.min(frame+1,data.replay.length-1);}if(frame===data.replay.length-1){playing=false;play.textContent='Replay again';}draw();}last=t;requestAnimationFrame(loop);}
 new ResizeObserver(draw).observe(canvas);draw();requestAnimationFrame(loop);
}
