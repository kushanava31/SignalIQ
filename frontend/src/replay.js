import {api} from '../services/api.js';
let R=[];
let NS=[0, 1, 2, 3, 8, 9, 10, 11], EW=[4, 5, 6, 7, 12, 13, 14, 15];
const cv=document.getElementById('cv'),ctx=cv.getContext('2d');
const S=2.0,C=320;
const X=x=>C+x*S, Y=y=>C-y*S;
let t=1,playing=false,speed=10,acc=0,last=0,pulse=0;
document.getElementById('pp').textContent='Play';
const params=new URLSearchParams(location.search);
if(params.has('t')){t=+params.get('t');playing=false;document.getElementById('pp').textContent='Play';}
function sigcolor(st,idx){for(const i of idx){if(st[i]=='G')return '#22c55e';}for(const i of idx){if(st[i]=='y')return '#eab308';}return '#ef4444';}
function draw(step){
 const r=R[Math.min(step-1,R.length-1)];
 ctx.clearRect(0,0,640,640);
 // roads
 ctx.fillStyle='#1e293b';
 ctx.fillRect(C-6.4*S,0,12.8*S,640); // NS road
 ctx.fillRect(0,C-6.4*S,640,12.8*S); // EW road
 // center lines
 ctx.strokeStyle='#475569';ctx.setLineDash([8,8]);ctx.lineWidth=1;
 ctx.beginPath();ctx.moveTo(C,0);ctx.lineTo(C,640);ctx.stroke();
 ctx.beginPath();ctx.moveTo(0,C);ctx.lineTo(640,C);ctx.stroke();
 ctx.setLineDash([]);
 // stop lines
 ctx.strokeStyle='#e2e8f0';ctx.lineWidth=2;
 for(const[a,b,c,d] of [[-6.4,6.4,0,0],[6.4,-6.4,0,0]] ){}
 ctx.beginPath();ctx.moveTo(X(-6.4),Y(6.4));ctx.lineTo(X(0),Y(6.4));ctx.stroke();
 ctx.beginPath();ctx.moveTo(X(6.4),Y(-6.4));ctx.lineTo(X(0),Y(-6.4));ctx.stroke();
 ctx.beginPath();ctx.moveTo(X(6.4),Y(6.4));ctx.lineTo(X(6.4),Y(0));ctx.stroke();
 ctx.beginPath();ctx.moveTo(X(-6.4),Y(-6.4));ctx.lineTo(X(-6.4),Y(0));ctx.stroke();
 // signal heads
 const nsC=sigcolor(r.s,NS),ewC=sigcolor(r.s,EW);
 function head(x,y,c){ctx.beginPath();ctx.arc(X(x),Y(y),6,0,7);ctx.fillStyle=c;ctx.fill();ctx.strokeStyle='#0b1220';ctx.lineWidth=1;ctx.stroke();}
 head(8.5,8.5,nsC); head(-8.5,-8.5,nsC); head(8.5,-8.5,ewC); head(-8.5,8.5,ewC);
 ctx.font='10px system-ui';ctx.fillStyle='#cbd5e1';
 ctx.fillText('N/S',X(12),Y(11)); ctx.fillText('N/S',X(-24),Y(-8));
 ctx.fillText('E/W',X(12),Y(-8)); ctx.fillText('E/W',X(-24),Y(11));
 // vehicles
 for(const v of r.v){
   const[id,x,y,ang,amb]=v;
   ctx.save();ctx.translate(X(x),Y(y));ctx.rotate((ang-90)*Math.PI/180*-1);
   if(amb){
     const pl=4+2*Math.sin(pulse/3);
     ctx.beginPath();ctx.arc(0,0,8+pl,0,7);ctx.fillStyle='rgba(239,68,68,0.25)';ctx.fill();
     ctx.fillStyle='#ef4444';ctx.fillRect(-3.25*S,-1.5*S,6.5*S,3*S);
     ctx.fillStyle='#fff';ctx.fillRect(-0.6*S,-2*S,1.2*S,4*S);ctx.fillRect(-2*S,-0.6*S,4*S,1.2*S);
   }else{
     ctx.fillStyle='#22d3ee';ctx.fillRect(-2.5*S,-1.2*S,5*S,2.4*S);
   }
   ctx.restore();
 }
 pulse++;
 // mode + clock
 const m=document.getElementById('mode');m.textContent=r.m;m.className='badge b-'+r.m;
 document.getElementById('clk').textContent='t = '+r.t+'s';
 document.getElementById('phase').textContent = r.m.includes('CLEARANCE')?'Safety transition: full 3-second yellow interval':(r.m=='EMERGENCY'?'Ambulance detected - holding green for W-E approach':(r.m=='RECOVERY'?'Clearing queues built up during priority':'Fixed-time signal cycle (NS 30s / EW 30s)'));
 for(const d of ['N','S','E','W']){document.getElementById('q'+d).style.width=Math.min(100,r.q[d]*10)+'%';document.getElementById('q'+d+'v').textContent=r.q[d];}
 if(!playing){document.getElementById('seek').value=step;}
}
function loop(ts){
 if(playing){acc+=(ts-last)/1000*speed;last=ts;
   while(acc>=1){acc-=1;t=Math.min(R.length,t+1);}
   draw(t);document.getElementById('seek').value=t;
 }else{last=ts;}
 requestAnimationFrame(loop);
}
document.getElementById('pp').onclick=()=>{if(t>=R.length){t=1;acc=0;}playing=!playing;document.getElementById('pp').textContent=playing?'Pause':'Play';};
document.getElementById('seek').oninput=e=>{playing=false;document.getElementById('pp').textContent='Play';t=+e.target.value;draw(t);};
window.seekTo=(n)=>{playing=false;t=n;draw(n);};
async function start(){
 try {
  const id=params.get('job');
  if(id){const d=await api(`/jobs/${id}/result`);R=d.replay;NS=d.ns_indices;EW=d.ew_indices;document.querySelector('.panel .card:nth-child(3)>div').textContent='New SUMO execution · '+d.ctrl+' · seed '+d.seed;document.querySelector('.sub').textContent=d.network_status;document.querySelector('.panel table').innerHTML='<tr><th>Metric</th><th>New SUMO execution</th></tr>'+[['Ambulance travel',d.amb_travel],['Ambulance signal stop',d.amb_wait_at_signal],['Regular-traffic wait',d.avg_wait_regular],['Max queue',d.max_queue]].map(([k,v])=>`<tr><td>${k}</td><td>${v===null?'Not completed':Number(v).toFixed(2)}</td></tr>`).join('');}
  else {R=await api('/study/replay');document.querySelector('.sub').textContent='Published recorded SUMO replay · historical evidence · seed 42';}
  t=Math.min(R.length,Math.max(1,Number.isFinite(t)?Math.round(t):1));document.getElementById('seek').max=R.length;draw(t);requestAnimationFrame(loop);
 }catch(e){document.querySelector('.sub').textContent=e.message;}
}
start();
