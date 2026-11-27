// Methods used by the study, including integrated processing steps.
export const algorithms = [
 ['RCGA / Genetic Algorithm','optimization',{algorithm:'ga'},'Tournament selection (k=3), real-valued blend crossover, Gaussian mutation (σ=8), two elites; green bounds 7–140 s. Report §5.4 / Appendix C; conference §III.'],
 ['Quantum-inspired evolutionary algorithm','optimization',{algorithm:'qiea'},'Six bits per green; P(1)=sin²θ, rotation 0.05π toward the best, 1% flips. Classical execution. Report §5.5 / Appendix C.'],
 ['Webster equisaturation','simulation',{plan:'webster'},'C=(1.5L+5)/(1−Y), bounded cycle 60–250 s; critical lane ratios allocate bounded greens. Report §5.3 / Appendix D; conference §III.'],
 ['BTP fixed-time baseline','simulation',{plan:'btp'},'Documented municipal phase durations, with yellow separated from green. Report §5.3; conference benchmark baseline.'],
 ['Equal green split','simulation',{plan:'equal'},'Distribute the baseline total green time equally across phases. Report §5.3; conference benchmark baseline.'],
 ['YOLOv4-tiny + NMS','camera',{detector:'yolo'},'OpenCV CPU inference at 416×416; vehicle classes, confidence filtering and NMS IoU 0.4. Report §5.6 / Appendix E.'],
 ['D-FINE Small','camera',{detector:'dfine'},'COCO pretrained Small detector with KerasHub / TensorFlow; fixed batches of five. Report §5.6 / Appendix E.'],
 ['D-FINE Nano','camera',{detector:'dfine_nano'},'COCO pretrained Nano variant used in the report’s three-frame detector comparison (§7.2, PDF p.32).'],
 ['YOLO + D-FINE ensemble','camera',{detector:'ensemble'},'Combine YOLOv4-tiny and D-FINE Small; confidence-ordered, class-agnostic IoU deduplication at 0.5. Report §5.6 / Appendix E.'],
 ['Centroid tracking + line crossings','camera',{detector:'ensemble'},'Nearest-centroid association within 90 px; expiry after 10 raw frames; crossing line at 0.88 frame height. Integrated with each detector. Report Appendix E.'],
 ['Camera demand normalization + retiming','retiming',{},'10-second mean visible counts / full-clip mean; select measured low or surge demand and evaluate Webster against the fixed and optimized plans. Requires completed detection. Report §5.6 / §7.2–7.3 / Appendix F.'],
 ['Ambulance fixed-time baseline','emergency',{controller:'baseline'},'Run the controlled ambulance experiment without priority intervention. Report §5.8 / Appendix H.'],
 ['Position-based ambulance priority','emergency',{controller:'priority_norec'},'Trigger within 150 m; three-second yellow clearance; hold approach green until the ambulance clears. Report §5.8 / Appendix H.'],
 ['Queue-aware recovery','emergency',{controller:'priority_rec'},'After priority, allocate recovery greens from measured approach-pair queues with g=clamp(3q,8,30) seconds and safe clearance transitions. Report §5.8 / Appendix H.'],
 ['SUMO microscopic model + routing','simulation',{plan:'btp'},'Actual Krauss car-following and shortest-path route generation on the study networks; TraCI measures halting vehicle-seconds per inserted vehicle. Simulator and routing components, rather than timing optimizers.'],
 ['Held-out optimizer evaluation','optimization',{algorithm:'benchmark'},'Train GA and QIEA on seeds 1–3, then compare five plans at three demand levels on seeds 101–108 (120 held-out episodes). Report §6–7.'],
 ['Paired controller evaluation','emergency',{controller:'validation'},'90 episodes: three controllers × three scenarios × ten paired seeds; means, standard deviations and paired t statistics. Report §5.8 / §7.4.'],
 ['Service-road route split','service_road',{},'Evaluate the baseline and illustrative bypass alternatives with the configured N→E route split in actual SUMO runs. Report service-road experiment / Appendix G.'],
];

export function installAlgorithms(forms){
 const section=document.createElement('section');section.id='algorithms';
 const title=document.createElement('h2');title.textContent='Research algorithms';section.append(title);
 const note=document.createElement('p');note.className='note';note.textContent='Choose a method to open its configured computation form. Integrated tracking, filtering and statistics run within their associated workflows. Review the inputs, then Run to queue an actual computation.';section.append(note);
 const grid=document.createElement('div');grid.className='algorithm-grid';
 for(const [name,kind,values,description] of algorithms){
  const card=document.createElement('article');card.className='card';
  const h=document.createElement('h3');h.textContent=name;
  const p=document.createElement('p');p.className='note';p.textContent=description;
  const button=document.createElement('button');button.type='button';button.className='secondary';button.textContent='Open workflow';button.setAttribute('aria-label',`Open ${name} workflow`);
  button.onclick=()=>{const f=forms.get(kind);for(const [key,value] of Object.entries(values))f.elements.namedItem(key).value=value;f.scrollIntoView({behavior:'smooth',block:'center'});f.querySelector('select,input,button').focus({preventScroll:true});};
  card.append(h,p,button);grid.append(card);
 }
 section.append(grid);document.querySelector('#cam').before(section);
 const link=document.createElement('a');link.href='#algorithms';link.textContent='Algorithms';document.querySelector('header nav').prepend(link);
}
