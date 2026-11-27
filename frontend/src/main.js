import {api,download,media,setToken} from '../services/api.js';
import {lineChart} from '../components/charts.js';
import {installAlgorithms} from '../components/algorithms.js';
import {twin} from '../components/twin.js';

const $=s=>document.querySelector(s);
const node=(tag,text,cls)=>{const n=document.createElement(tag);if(text!==undefined)n.textContent=text;if(cls)n.className=cls;return n;};
const format=v=>v===null||v===undefined?'—':Number(v).toLocaleString(undefined,{maximumFractionDigits:2});
const junctionSelect='<label>Junction<select name="junction"><option value="silk_board">Silk Board</option><option value="marathahalli">Marathahalli Bridge</option></select></label>';
const seed='<label>Simulation seed<input name="seed" type="number" min="0" max="2147483647" value="101" required></label>';
const demand='<label>Demand multiplier<input name="scale" type="number" min="0.05" max="2" step="0.01" value="1" required></label>';
const plan='<label>Signal plan<select name="plan"><option value="btp">BTP fixed-time</option><option value="webster">Webster retimed</option><option value="equal">Equal split</option><option value="custom">Custom greens</option></select></label><label>Custom greens (seconds)<input name="greens" placeholder="127,67,37" aria-label="Custom green times"></label>';

$('header').insertAdjacentHTML('beforeend','<nav aria-label="Dashboard sections"><a href="#cam">Camera AI</a><a href="#loop">Retiming</a><a href="#orig">Optimization</a><a href="#road">Service road</a><a href="#amb">Ambulance</a><a href="#live">Live traffic</a><a href="#jobs">Jobs</a></nav>');
const workflowForms=new Map();
let availableDetectors=null;
function form(section,title,html,kind){
 const card=node('div',undefined,'card');card.append(node('h3',title));
 const f=node('form',undefined,'controls');f.innerHTML=html+'<button type="submit">Run '+title.toLowerCase()+'</button>';
 const status=node('p','', 'note');status.setAttribute('role','status');
 const output=node('div',undefined,'result');output.id='output-'+kind;
 card.append(f,status,output);$(section).append(card);
 f.addEventListener('submit',async e=>{
  e.preventDefault();const button=f.querySelector('button');button.disabled=true;status.className='note';status.textContent='Submitting computation…';
  try{
   const data=Object.fromEntries(new FormData(f));const request={kind};
   const numeric=['seed','scale','population','generations','every','max_seconds','confidence','svc_split'];
   for(const [key,value] of Object.entries(data)){
    if(key==='greens'){if(data.plan==='custom')request.greens=value.split(',').map(v=>Number(v.trim()));continue;}
    if(value!=='')request[key]=numeric.includes(key)?Number(value):value;
   }
   if(kind==='optimization' && request.algorithm==='benchmark'){request.kind='benchmark';delete request.algorithm;}
   if(kind==='emergency' && request.controller==='validation'){request.kind='emergency_validation';delete request.controller;}
   if(kind==='camera' && availableDetectors && !availableDetectors.has(request.detector))throw new Error('Restart the backend after active jobs finish to enable D-FINE Nano. Your current server was started before this update.');
   const job=await api('/jobs',{method:'POST',body:JSON.stringify(request)});
   status.textContent='Queued. Progress and results appear below and in persisted jobs.';
   jobs.set(job.id,job);destinations.set(job.id,output);watch(job.id);refreshJobs();
  }catch(error){status.className='note error';status.textContent=error.message;}
  finally{button.disabled=false;}
 });
 workflowForms.set(kind,f);
 return f;
}

const cameraForm=form('#cam','Process recorded video','<label>Video source<select name="source_id" id="video-source"><option value="reference">Original Trinity Circle recorded clip</option></select></label><label>Detector<select name="detector"><option value="yolo">YOLOv4-tiny</option><option value="dfine">D-FINE small</option><option value="dfine_nano">D-FINE nano</option><option value="ensemble">YOLO + D-FINE ensemble</option></select></label><label>Sample every N frames<input name="every" type="number" value="5" min="1" max="60" required></label><label>Maximum seconds<input name="max_seconds" type="number" value="120" min="1" max="120" required></label><label>Confidence threshold<input name="confidence" type="number" value="0.3" step="0.05" min="0.05" max="0.95" required></label>','camera');
const upload=node('form',undefined,'controls');upload.innerHTML='<label>Upload recorded footage<input type="file" accept="video/*,.mkv" required></label><button type="submit" class="secondary">Upload video</button><span role="status" class="note"></span>';cameraForm.after(upload);
upload.addEventListener('submit',async e=>{e.preventDefault();const b=upload.querySelector('button'),s=upload.querySelector('span');b.disabled=true;s.textContent='Uploading…';try{const data=new FormData();data.append('file',upload.querySelector('input').files[0]);const result=await api('/uploads',{method:'POST',body:data});const option=node('option',result.filename);option.value=result.id;$('#video-source').append(option);$('#video-source').value=result.id;s.textContent='Uploaded and validated. Select a detector to process it.';}catch(error){s.textContent=error.message;}finally{b.disabled=false;}});
form('#loop','Camera-demand retiming',junctionSelect+'<label>Completed detection<select name="camera_job_id" id="camera-jobs" required><option value="">Process a video first</option></select></label><label>Observed demand level<select name="level"><option value="low">Low — minimum 10-second index</option><option value="surge">Surge — maximum 10-second index</option></select></label>','retiming');
form('#orig','Offline optimization',junctionSelect+'<label>Algorithm<select name="algorithm"><option value="ga">Real-coded Genetic Algorithm (RCGA / GA)</option><option value="qiea">Quantum-inspired EA (classical)</option><option value="benchmark">Full benchmark: train both + 120 held-out runs</option></select></label><label>Population<input name="population" type="number" value="10" min="3" max="20" required></label><label>Generations<input name="generations" type="number" value="8" min="1" max="20" required></label>','optimization');
form('#orig','SUMO simulation',junctionSelect+plan+demand+seed,'simulation');
form('#road','Service-road comparison',seed+'<label>Illustrative N→E split<input name="svc_split" type="number" min="0" max="1" step="0.01" value="0.15" required></label>','service_road');
form('#amb','Ambulance simulation','<label>Controller<select name="controller"><option value="priority_rec">Priority + queue recovery</option><option value="priority_norec">Priority only</option><option value="baseline">Fixed-time baseline</option><option value="validation">Full validation: 90 runs</option></select></label><label>Traffic scenario<select name="scenario"><option value="balanced">Balanced 400 veh/h per approach</option><option value="heavy">Heavy 700 veh/h per approach</option><option value="asymmetric">Asymmetric NS 800 / EW 300</option></select></label>'+seed,'emergency');
$('#orig').append(node('p','New Marathahalli runs use a reconstruction from current OpenStreetMap data. Published values above are retained as historical evidence. GA/QIEA use training seeds 1–3 and RNG seed 7; benchmarks use held-out seeds 101–108.', 'note workspace-note'));
for(const section of ['#loop','#road','#amb'])$(section+' h2').after(node('p','Published study evidence is preserved below. Use the controls in this section to generate and inspect new backend results.','note'));
$('#prov .card').insertAdjacentHTML('beforeend','<p class="note">Network data © <a href="https://www.openstreetmap.org/copyright">OpenStreetMap contributors (ODbL)</a>. Trinity Circle recording by Gpkp, <a href="https://creativecommons.org/licenses/by-sa/4.0/">CC BY-SA 4.0</a>; detector videos are resized and annotated adaptations.</p>');
$('#amb').append(node('p','New runs use the reconstructed 300 m synthetic test network and explicit three-second clearance, including recovery. Results may differ from the published replay.', 'note workspace-note'));
const jobSection=node('section');jobSection.id='jobs';jobSection.append(node('h2','Persisted computations'));const jobList=node('div');jobSection.append(jobList);$('.wrap').append(jobSection);
const jobs=new Map(),destinations=new Map(),watching=new Set(),savedOutputs=new Map();

function table(headers,rows){
 const wrapper=node('div',undefined,'table-scroll'),t=node('table'),head=node('thead'),tr=node('tr');headers.forEach(h=>tr.append(node('th',h)));head.append(tr);t.append(head);const body=node('tbody');rows.forEach(values=>{const row=node('tr');values.forEach(v=>row.append(node('td',String(v))));body.append(row);});t.append(body);wrapper.append(t);return wrapper;
}
function metrics(container,d){
 const keys=[['avg_wait_s','Average wait (s)'],['mean_queue_veh','Mean queue'],['max_queue_veh','Max queue'],['throughput','Throughput'],['inserted','Inserted'],['unfinished','Unfinished'],['amb_travel','Ambulance travel (s)'],['amb_wait_at_signal','Ambulance signal stop (s)'],['avg_wait_regular','Regular-traffic wait (s)'],['max_queue','Max queue']];
 const rows=keys.filter(([k])=>k in d).map(([k,label])=>[label,format(d[k])]);if(rows.length)container.append(table(['Metric','New execution'],rows));
}
function chart(container,points,label){const c=node('canvas');c.setAttribute('role','img');c.setAttribute('aria-label',label);container.append(c);lineChart(c,points,{label});if(points.some(p=>p.name))container.append(node('p',points.map(p=>p.name).join(' · '),'note'));}
async function render(job,container){
 container.replaceChildren(node('p','Loading actual results…','note'));
 try{
  const d=await api(`/jobs/${job.id}/result`);container.replaceChildren();container.append(node('h4','New computation results'));
  if(d.network_status)container.append(node('p',d.network_status,'note'));
  if(d.scope)container.append(node('p',d.scope,'note'));
  if(d.profile_note)container.append(node('p',d.profile_note,'note'));
  if(d.source_credit)container.append(node('p',d.source_credit,'note'));
  metrics(container,d);
  if(d.network_shapes && d.replay?.length)twin(container,d);
  if(d.queue_series)chart(container,[{points:d.queue_series}],'Stopped approach vehicles over simulation time (s)');
  if(d.history && Array.isArray(d.history)){container.append(node('p',`Selected greens: ${d.plan.join(', ')} s · Training mean wait: ${format(d.train_fitness)} s`,'note'));chart(container,[{points:d.history.map(x=>[x.gen,x.best_wait])}],'Best training wait (s), generation');metrics(container,d.validation);}
  if(d.history && !Array.isArray(d.history))chart(container,Object.entries(d.history).map(([name,h])=>({name,points:h.map(p=>[p.gen,p.best_wait])})),'GA / QIEA best training wait (s), generation');
  if(d.frames_processed){
   container.append(table(['Sampled frames','Mean visible','Peak visible','Tracks','Line crossings'],[[d.frames_processed,format(d.mean_visible),d.peak_visible,d.unique_tracks,d.line_crossings]]));
   chart(container,[{points:d.profile.map(p=>[p.t,p.mean_visible])}],'New detector output: mean visible vehicles / 10-second bin');
   const v=node('video');v.controls=true;v.preload='metadata';v.src=await media(`/jobs/${job.id}/artifacts/annotated.webm`);container.append(v);
  }
  if(d.measured_scale)container.append(node('p',`Measured demand index: ${format(d.measured_scale)}×. Eight held-out seeds per plan.`,'note'));
  if(Array.isArray(d.plans))container.append(table(['Plan','Greens (s)','Wait mean ± std (s)','Max queue','Throughput'],d.plans.map(p=>[p.name,p.greens.join(', '),`${format(p.metrics.avg_wait_s.mean)} ± ${format(p.metrics.avg_wait_s.std)}`,format(p.metrics.max_queue_veh.mean),format(p.metrics.throughput.mean)])));
  if(d.scenarios)container.append(table(['Demand','Plan','Greens','Wait mean ± std (s)','Max queue','Throughput'],d.scenarios.map(r=>[r.scale+'×',r.name,r.greens.join(', '),`${format(r.metrics.avg_wait_s.mean)} ± ${format(r.metrics.avg_wait_s.std)}`,format(r.metrics.max_queue_veh.mean),format(r.metrics.throughput.mean)])));
  if(d.scenarios)chart(container,d.scenarios.filter(r=>r.scale===1).map(r=>({name:r.name,points:r.runs[0].queue_series})),'Design-demand queue comparison, held-out seed 101');
  if(d.runs?.[0]?.metrics)container.append(table(['Network scenario','Wait (s)','Max queue','Throughput','Service-road users'],d.runs.map(r=>[r.name,format(r.metrics.avg_wait_s),r.metrics.max_queue_veh,r.metrics.throughput,r.metrics.svc_E_vehicles??'—'])));
  if(d.runs?.[0]?.metrics?.network_shapes){const select=node('select');select.setAttribute('aria-label','Service road replay network');d.runs.forEach((r,i)=>{const o=node('option',r.name);o.value=i;select.append(o);});const replay=node('div');select.onchange=()=>{replay.replaceChildren();twin(replay,d.runs[Number(select.value)].metrics);};container.append(select,replay);twin(replay,d.runs[0].metrics);}
  if(d.summary)container.append(table(['Scenario','Controller','Ambulance travel (s)','Ambulance stop (s)','Other wait (s)'],d.summary.map(r=>[r.scenario,r.controller,format(r.metrics.amb_travel?.mean),format(r.metrics.amb_wait_at_signal?.mean),format(r.metrics.avg_wait_regular?.mean)])));
  if(job.kind==='emergency'){$('#amb iframe').src='/ambulance.html?job='+job.id;container.append(node('p','The interactive replay above now shows this new SUMO run.','note'));}
  const compact=value=>{if(Array.isArray(value))return value.length>30?`${value.length} records in downloadable JSON`:value.map(compact);if(value&&typeof value==='object')return Object.fromEntries(Object.entries(value).map(([k,v])=>[k,['replay','timeline','network_shapes','crossings','runs'].includes(k)&&Array.isArray(v)?`${v.length} records in downloadable JSON`:compact(v)]));return value;};
  const details=node('details');details.append(node('summary','Inspect result metadata'));details.append(node('pre',JSON.stringify(compact(d),null,2)));container.append(details);
 }catch(e){container.replaceChildren(node('p',e.message,'error'));}
}
function refreshJobs(){
 const existing=new Map([...jobList.querySelectorAll('.job')].map(c=>[c.dataset.jobId,c]));const sorted=[...jobs.values()].sort((a,b)=>b.created_at.localeCompare(a.created_at));
 if(!sorted.length){jobList.replaceChildren(node('p','No computations yet. Submit a workflow above.','note'));}
 else if(!existing.size)jobList.replaceChildren();
 for(const job of sorted){
  const previous=existing.get(job.id);
  if(previous?.dataset.status===job.status){previous.querySelector('progress').value=job.progress;previous.querySelector('.job-status-message').textContent=job.error||job.message||'Queued';continue;}
  const card=node('div',undefined,'job'),head=node('div',undefined,'job-head');card.dataset.jobId=job.id;card.dataset.status=job.status;head.append(node('b',`${job.kind.replaceAll('_',' ')} · ${job.status}`),node('span',new Date(job.created_at).toLocaleString(),'note'));card.append(head);
  const progress=node('progress');progress.max=1;progress.value=job.progress;progress.setAttribute('aria-label',`${job.kind} progress`);card.append(progress,node('p',job.error||job.message||'Queued',job.error?'note error job-status-message':'note job-status-message'));
  const actions=node('div',undefined,'controls');
  if(job.status==='succeeded'){
   const show=node('button','Show results');show.className='secondary';const out=savedOutputs.get(job.id)||node('div',undefined,'result');savedOutputs.set(job.id,out);show.onclick=()=>render(job,out);actions.append(show);
   const save=node('button','Download JSON');save.className='secondary';save.onclick=()=>download(`/jobs/${job.id}/result`,`signaliq-${job.kind}-${job.id.slice(0,8)}.json`).catch(e=>alert(e.message));actions.append(save);card.append(actions,out);
  }else if(['queued','running'].includes(job.status)){
   const cancel=node('button','Cancel');cancel.className='secondary';cancel.onclick=async()=>{try{jobs.set(job.id,await api(`/jobs/${job.id}/cancel`,{method:'POST'}));refreshJobs();}catch(e){alert(e.message);}};actions.append(cancel);card.append(actions);
  }
  if(job.status==='failed'){const log=node('button','Download execution log');log.className='secondary';log.onclick=()=>download(`/jobs/${job.id}/artifacts/execution.log`,'execution.log').catch(e=>alert(e.message));card.append(log);}
  if(['failed','cancelled'].includes(job.status)){const retry=node('button','Retry computation');retry.className='secondary';retry.onclick=async()=>{try{const next=await api(`/jobs/${job.id}/retry`,{method:'POST'});jobs.set(next.id,next);watch(next.id);refreshJobs();}catch(e){alert(e.message);}};card.append(retry);}
  if(previous)previous.replaceWith(card);else jobList.insertBefore(card,jobList.children[sorted.indexOf(job)]||null);
 }
 const cameraSelect=$('#camera-jobs'),selected=cameraSelect.value;cameraSelect.replaceChildren();
 const completed=sorted.filter(j=>j.kind==='camera'&&j.status==='succeeded');
 if(!completed.length){const o=node('option','Process a video first');o.value='';cameraSelect.append(o);}
 for(const job of completed){const o=node('option',`${job.request.detector} · ${job.request.max_seconds}s · ${new Date(job.created_at).toLocaleString()}`);o.value=job.id;cameraSelect.append(o);}
 if(completed.some(j=>j.id===selected))cameraSelect.value=selected;
}
async function watch(id){
 if(watching.has(id))return;watching.add(id);
 const poll=async()=>{
  try{
   const job=await api(`/jobs/${id}`);jobs.set(id,job);refreshJobs();
   if(['queued','running'].includes(job.status)){setTimeout(poll,1500);return;}
   watching.delete(id);
   const out=destinations.get(id);if(out){if(job.status==='succeeded')render(job,out);else out.replaceChildren(node('p',job.error||job.status,'error'));}
  }catch(e){watching.delete(id);$('#connection').textContent='Connection interrupted: '+e.message;}
 };poll();
}

async function loadStudy(){
 const study=await api('/study');lineChart($('#prof'),[{points:study.profile}],{label:'Published YOLO output, vehicles / 10-second bin'});
 const body=$('#adaptive tbody');body.replaceChildren();
 for(const j of ['silk_board','marathahalli'])for(const lv of ['low','surge']){
  const d=study.adaptive[j][lv],b=d.plans['BTP fixed-time'].avg_wait_s,w=d.plans['Webster retimed @camera level'].avg_wait_s,g=d.plans['GA offline plan']?.avg_wait_s;
  const pc=100*(b-w)/b,row=node('tr');
  [`${j==='silk_board'?'Silk Board':'Marathahalli'} — camera ${lv} (${d.scale}×)`,`${b.toFixed(1)} s`,`${w.toFixed(1)} s`,g?`${g.toFixed(1)} s`:'—',`${Math.abs(pc).toFixed(0)}% ${pc>=0?'better':'worse'}`].forEach(v=>row.append(node('td',v)));row.lastChild.className=pc>=0?'up':'down';body.append(row);
 }
 const original=$('#orig table tbody');original.replaceChildren();
 for(const j of ['marathahalli','silk_board']){const row=node('tr');[j==='silk_board'?'Silk Board':'Marathahalli Bridge',...study.benchmarks[j].map(v=>v.toFixed(1)+' s')].forEach(v=>row.append(node('td',v)));original.append(row);}
}
async function loadLive(){
 $('#tstat').textContent='Fetching real TomTom traffic data…';$('#trows').replaceChildren();
 try{
  const d=await api('/traffic');if(!d.configured){$('#tstat').textContent=d.message;return;}
  for(const p of d.points){const card=node('div',undefined,'card stat');card.append(node('b',p.error?'Unavailable':`${p.currentSpeed} km/h`),node('i',p.name),node('p',p.error||`Free-flow ${p.freeFlowSpeed} km/h · Congestion ${p.congestion??'—'}%`,'note'));$('#trows').append(card);}
  $('#tstat').textContent=`TomTom fetched ${new Date(d.fetchedAt).toLocaleString()}${d.cached?' · cached for up to 60 seconds':''}. Nearest-road estimated speeds.`;
 }catch(e){$('#tstat').textContent='Live traffic request failed: '+e.message;}
}
const refresh=node('button','Refresh live speeds');refresh.className='secondary';refresh.onclick=loadLive;$('#live .card').append(refresh);
const auth=node('form',undefined,'controls');auth.innerHTML='<label>Backend access token (if configured)<input type="password" autocomplete="off" aria-label="Backend access token"></label><button type="submit" class="secondary">Connect backend</button>';$('header').append(auth);
auth.onsubmit=e=>{e.preventDefault();setToken(auth.querySelector('input').value);start();};
async function start(){
 try{
  const health=await api('/health');availableDetectors=new Set(health.detectors||['yolo','dfine','ensemble']);$('#connection').textContent=`Backend connected · ${health.versions['eclipse-sumo']?'SUMO '+health.versions['eclipse-sumo']:'SUMO unavailable'} · Persistent SQLite · ${health.tomtom_configured?'TomTom configured':'TomTom key required'}`;
  await loadStudy();const list=await api('/jobs');list.forEach(j=>{jobs.set(j.id,j);if(['queued','running'].includes(j.status))watch(j.id);});refreshJobs();loadLive();
 }catch(e){$('#connection').textContent='Backend connection failed: '+e.message;$('#connection').className='note error';$('#tstat').textContent='Live traffic unavailable: backend connection failed.';}
}
installAlgorithms(workflowForms);
start();
