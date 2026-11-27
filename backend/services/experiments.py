import json
import statistics
import hashlib
import os
import multiprocessing
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
from algorithms import simulate,baselines,optimizers,emergency
from algorithms.junctions import JUNCTIONS
from config.settings import DATA,JOBS
from . import storage

TRAIN=[1,2,3];TEST=list(range(101,109));SCALES=[.8,1.,1.2]
REPORTED_PLANS={'silk_board':{'ga':[110,62,38],'qiea':[110,58,37]},'marathahalli':{'ga':[65,46],'qiea':[60,30]}}

def aggregate(runs):
    keys=['avg_wait_s','max_queue_veh','throughput','inserted','mean_queue_veh']
    return {k:{'mean':statistics.mean(r[k] for r in runs),'std':statistics.pstdev(r[k] for r in runs)} for k in keys}

def _episode(args):
    j,g,directory,seed,scale,duration=args
    return simulate.run(j,g,directory,seed=seed,scale=scale,end=duration)

def execute(jid,req):
    if req['kind'] in ('optimization','benchmark','retiming'):
        count=max(1,min(3,int(os.getenv('SIGNALIQ_TRAINING_PROCESSES','3'))))
        with ProcessPoolExecutor(max_workers=count,mp_context=multiprocessing.get_context('spawn'),initializer=simulate.get_traci) as pool:return _execute(jid,req,pool)
    return _execute(jid,req,None)

def _execute(jid,req,pool):
    folder=JOBS/jid
    j=req['junction'];kind=req['kind']
    def progress(p,message):storage.update(jid,progress=p,message=message)
    def sim(g,seed=req['seed'],scale=req['scale'],**kwargs):
        return simulate.run(j,g,folder,seed=seed,scale=scale,end=req['duration'],**kwargs)
    def episodes(g,seeds,scale):
        args=[(j,g,str(folder),s,scale,req['duration']) for s in seeds]
        return list(pool.map(_episode,args)) if pool else [_episode(a) for a in args]
    def plan():
        return {'btp':lambda:baselines.btp(j),'equal':lambda:baselines.equal(j),'webster':lambda:baselines.webster(j,simulate.network_path(j),req['scale'])[0],'custom':lambda:req['greens']}[req['plan']]()
    if kind=='simulation':return sim(plan(),replay=True)
    if kind=='optimization':
        history=[];evaluations=0
        def evaluate(g):
            nonlocal evaluations
            result=statistics.mean(r['avg_wait_s'] for r in episodes(g,TRAIN,req['scale']))
            evaluations+=1
            progress(min(.98,evaluations/(req['population']*req['generations'])),f'{evaluations} plans evaluated on training seeds 1–3')
            return result
        def log(gen,fitness,greens):history.append({'gen':gen,'best_wait':fitness,'plan':list(greens)})
        greens,fitness=getattr(optimizers,req['algorithm'])(evaluate,baselines.btp(j),pop=req['population'],gens=req['generations'],seed=7,log=log)
        progress(.99,'Evaluating selected plan on held-out seed 101')
        return {'algorithm':req['algorithm'],'plan':greens,'train_fitness':fitness,'history':history,'training_seeds':TRAIN,'rng_seed':7,'evaluated_plans':evaluations,'validation':sim(greens,seed=101),'scope':'classical simulation-in-the-loop optimization'}
    if kind=='benchmark':
        # Retrain both optimizers before testing; historical reported plans remain a separate source.
        plans={'BTP':baselines.btp(j),'Webster':baselines.webster(j,simulate.network_path(j))[0],'Equal split':baselines.equal(j)}
        histories={};steps=0;training_jobs={}
        fingerprint=hashlib.sha256(simulate.network_path(j).read_bytes()).hexdigest()
        for alg in ['ga','qiea']:
            reused=None
            for candidate in storage.list_jobs(100):
                saved=candidate['request']
                if candidate['kind']=='optimization' and candidate['status']=='succeeded' and saved['junction']==j and saved['algorithm']==alg and saved['population']==req['population'] and saved['generations']==req['generations'] and saved['duration']==req['duration'] and saved['scale']==1.:
                    prior=json.loads((JOBS/candidate['id']/'result.json').read_text(encoding='utf-8'))
                    if prior['validation']['network_sha256']==fingerprint and prior['validation'].get('research_source_sha256')==simulate.methodology_hash():
                        reused=prior;training_jobs[alg]=candidate['id'];break
            if reused:
                plans[alg.upper()]=reused['plan'];histories[alg]=reused['history']
                progress(.15 if alg=='ga' else .3,f'Reused verified {alg.upper()} training on identical network and settings')
                continue
            history=[]
            def evaluate(g):return statistics.mean(r['avg_wait_s'] for r in episodes(g,TRAIN,1.))
            def training_log(g,f,p):
                history.append({'gen':g,'best_wait':f,'plan':list(p)})
                progress((0 if alg=='ga' else .15)+.15*(g+1)/req['generations'],f'{alg.upper()} generation {g+1}/{req["generations"]}, best training wait {f:.2f} s')
            best,fitness=getattr(optimizers,alg)(evaluate,baselines.btp(j),pop=req['population'],gens=req['generations'],seed=7,log=training_log)
            plans[alg.upper()]=best;histories[alg]=history
            progress(.15 if alg=='ga' else .3,f'{alg.upper()} training complete')
        scenarios=[];total=len(plans)*len(SCALES)*len(TEST)
        for scale in SCALES:
            for name,greens in plans.items():
                runs=[]
                for seed,r in zip(TEST,episodes(greens,TEST,scale)):
                    runs.append(r);steps+=1
                    progress(.3+.69*steps/total,f'{name}, demand {scale}, held-out seed {seed}')
                scenarios.append({'scale':scale,'name':name,'greens':greens,'metrics':aggregate(runs),'runs':runs})
        return {'junction':j,'plans':plans,'history':histories,'scenarios':scenarios,'training_seeds':TRAIN,'held_out_seeds':TEST,'duration':req['duration'],'reused_training_jobs':training_jobs,'network_status':'reconstructed current OSM' if j=='marathahalli' else 'report generator'}
    if kind=='service_road':
        runs=[]
        for ramp,split,label in [(False,0.,'Original 8-edge'),(True,0.,'Ramp, no service flow'),(True,req['svc_split'],'Ramp, illustrative split')]:
            r=sim(baselines.btp(j),ramp=ramp,svc_split=split,replay=True);runs.append({'name':label,'metrics':r})
            progress(len(runs)/3,label+' completed')
        return {'runs':runs,'split':req['svc_split'],'scope':'single-seed illustrative routing scenario; no isolated causal benefit established'}
    if kind in ('emergency','emergency_validation'):
        if kind=='emergency':return emergency.run(folder,req['controller'],req['seed'],req['scenario'])
        rows=[]
        for scenario in ['balanced','heavy','asymmetric']:
            for seed in range(41,51):
                for ctrl in ['baseline','priority_norec','priority_rec']:
                    r=emergency.run(folder,ctrl,seed,scenario,False);r.pop('replay');rows.append(r)
                    progress(len(rows)/90,f'{len(rows)}/90 ambulance validation episodes')
        summary=[]
        for scenario in ['balanced','heavy','asymmetric']:
            for ctrl in ['baseline','priority_norec','priority_rec']:
                selected=[r for r in rows if r['scenario']==scenario and r['ctrl']==ctrl]
                metrics={m:{'mean':statistics.mean(r[m] for r in selected),'std':statistics.pstdev(r[m] for r in selected)} for m in ['amb_travel','amb_wait_at_signal','avg_wait_regular','max_queue'] if all(r[m] is not None for r in selected)}
                summary.append({'scenario':scenario,'controller':ctrl,'metrics':metrics})
        paired=[]
        for scenario in ['balanced','heavy','asymmetric']:
            d=[next(r['avg_wait_regular'] for r in rows if r['scenario']==scenario and r['seed']==s and r['ctrl']=='priority_rec')-next(r['avg_wait_regular'] for r in rows if r['scenario']==scenario and r['seed']==s and r['ctrl']=='priority_norec') for s in range(41,51)]
            sd=statistics.stdev(d)
            paired.append({'scenario':scenario,'n':10,'mean_recovery_minus_priority':statistics.mean(d),'paired_t':statistics.mean(d)/(sd/10**.5) if sd else None})
        return {'runs':rows,'summary':summary,'paired':paired,'scope':'90 actual SUMO runs; reconstructed synthetic network with corrected clearance'}
    if kind=='camera':
        from .camera import process
        if req['source_id']=='reference':path=DATA/'trinity_circle_2025.webm'
        else:
            upload=storage.upload(req['source_id'])
            if not upload:raise ValueError('Uploaded video does not exist')
            path=Path(upload['path'])
        if not path.exists():raise FileNotFoundError('Reference footage missing; run scripts/download_assets.py or upload a recorded clip')
        output=process(path,folder,req['detector'],req['every'],req['max_seconds'],req['confidence'],req['line_y'],progress)
        if req['source_id']=='reference':
            output['source_credit']='Trinity circle, Bangalore (2025), Gpkp, Wikimedia Commons, CC BY-SA 4.0; resized with detector overlays'
            output['source_url']='https://commons.wikimedia.org/wiki/File:Trinity_circle,_Bangalore_(2025).webm'
            output['licence_url']='https://creativecommons.org/licenses/by-sa/4.0/'
        return output
    if kind=='retiming':
        camera=storage.get(req['camera_job_id'])
        if not camera or camera['status']!='succeeded' or camera['kind']!='camera':raise ValueError('Select a successfully completed camera job')
        result=json.loads((JOBS/camera['id']/'result.json').read_text(encoding='utf-8'))
        values=[p['demand_index'] for p in result['profile']]
        scale=min(values) if req['level']=='low' else max(values)
        if not .05<=scale<=2.:raise ValueError('Measured demand outside supported [0.05,2.0] range; inspect video detections')
        greens,ratios=baselines.webster(j,simulate.network_path(j),scale)
        plans={'BTP':baselines.btp(j),'Webster retimed':greens,'Reported GA design plan':REPORTED_PLANS[j]['ga']}
        output=[];n=0
        for name,g in plans.items():
            runs=[]
            for seed,r in zip(TEST,episodes(g,TEST,scale)):
                runs.append(r);n+=1;progress(n/24,f'{name}: seed {seed}')
            output.append({'name':name,'greens':g,'metrics':aggregate(runs),'runs':runs})
        return {'camera_job_id':camera['id'],'level':req['level'],'measured_scale':scale,'observed_profile_bins':len(values),'profile_note':'Only one demand bin observed; low and surge are identical' if len(values)<2 else None,'phase_flow_ratios':ratios,'plans':output,'held_out_seeds':TEST,'scope':'offline retiming at camera-visible demand index; not live adaptive control'}
    raise ValueError('Unsupported job type')
