export function lineChart(canvas,series,{label='Vehicles',colors=['#2dd4bf','#60a5fa','#f59e0b','#f87171','#c084fc']}={}){
 const draw=()=>{
  const w=Math.max(260,canvas.clientWidth),h=220,dpr=window.devicePixelRatio||1;
  canvas.width=w*dpr;canvas.height=h*dpr;const x=canvas.getContext('2d');x.scale(dpr,dpr);
  const points=series.flatMap(s=>s.points);if(!points.length)return;
  const maxX=Math.max(1,...points.map(p=>p[0])),maxY=Math.max(1,...points.map(p=>p[1]))*1.15;
  const left=44,top=22,right=w-15,bottom=185;
  x.font='11px system-ui';x.fillStyle='#8b98a9';x.fillText(label,left,12);
  for(let i=0;i<=4;i++){const y=top+(bottom-top)*i/4;x.strokeStyle='#1f2c3d';x.beginPath();x.moveTo(left,y);x.lineTo(right,y);x.stroke();x.fillText((maxY*(1-i/4)).toFixed(0),4,y+3);}
  series.forEach((s,index)=>{x.strokeStyle=colors[index%colors.length];x.lineWidth=2;x.beginPath();s.points.forEach(([t,v],i)=>{const px=left+(right-left)*t/maxX,py=bottom-(bottom-top)*v/maxY;i?x.lineTo(px,py):x.moveTo(px,py);});x.stroke();});
  x.fillStyle='#8b98a9';x.fillText('0',left,202);x.fillText(String(Math.round(maxX)),right-28,202);
 };
 const observer=new ResizeObserver(draw);observer.observe(canvas);draw();
 return ()=>observer.disconnect();
}
