"""Inspect real local API jobs and write an auditable verification snapshot."""
import json
import sys
from pathlib import Path
from datetime import datetime,timezone
from urllib.request import urlopen
BASE=sys.argv[1] if len(sys.argv)>1 else 'http://127.0.0.1:8000/api'
ROOT=Path(__file__).resolve().parents[1]

def get(path):return json.load(urlopen(BASE+path,timeout=60))

def main():
    jobs=get('/jobs?limit=100');records=[]
    for job in jobs:
        entry={k:job[k] for k in ['id','kind','status','request','created_at','updated_at','error']}
        if job['status']=='failed':
            matching=next((j['id'] for j in jobs if j['status']=='succeeded' and j['request']==job['request']),None)
            entry['resolved_by_job_id']=matching
        if job['status']=='succeeded':
            d=get('/jobs/'+job['id']+'/result')
            if job['kind']=='camera':entry['summary']={k:d[k] for k in ['detector','frames_processed','mean_visible','peak_visible','elapsed_s']}
            elif job['kind']=='simulation':entry['summary']={k:d[k] for k in ['avg_wait_s','mean_queue_veh','max_queue_veh','throughput','inserted','network_status','network_sha256']}
            elif job['kind']=='optimization':entry['summary']={k:d[k] for k in ['algorithm','plan','train_fitness','evaluated_plans','history']}
            elif job['kind']=='benchmark':entry['summary']={k:d[k] for k in ['junction','plans','training_seeds','held_out_seeds','duration','reused_training_jobs','network_status']};entry['scenarios']=[{k:r[k] for k in ['scale','name','greens','metrics']} for r in d['scenarios']]
            elif job['kind']=='retiming':entry['summary']={k:d[k] for k in ['measured_scale','level','held_out_seeds']};entry['plans']=[{k:r[k] for k in ['name','greens','metrics']} for r in d['plans']]
            elif job['kind']=='service_road':entry['summary']=[{'name':r['name'],**{k:v for k,v in r['metrics'].items() if k in ['avg_wait_s','max_queue_veh','throughput','svc_E_vehicles']}} for r in d['runs']]
            elif job['kind']=='emergency':entry['summary']={k:d[k] for k in ['ctrl','scenario','amb_travel','amb_wait_at_signal','avg_wait_regular','max_queue','transitions']}
            elif job['kind']=='emergency_validation':entry['summary']=d['summary'];entry['paired']=d['paired'];entry['runs']=len(d['runs'])
        records.append(entry)
    unresolved=[r['id'] for r in records if r['status']=='failed' and not r.get('resolved_by_job_id')]
    result={'verified_at_utc':datetime.now(timezone.utc).isoformat(),'health':get('/health'),'unresolved_failed_jobs':unresolved,'jobs':records}
    out=ROOT.parent/'docs/verification.json'
    out.write_text(json.dumps(result,indent=2),encoding='utf-8')
    counts={s:sum(j['status']==s for j in jobs) for s in ['queued','running','succeeded','failed','cancelled']}
    print(json.dumps(counts))

if __name__=='__main__':main()
