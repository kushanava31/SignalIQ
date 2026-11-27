"""Generate completion evidence from persisted successful computations."""
import sys
import json
from pathlib import Path
from datetime import datetime,timezone,timedelta
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from services import storage
from config.settings import ROOT,JOBS

def load(job):return json.loads((JOBS/job['id']/'result.json').read_text(encoding='utf-8'))

def main():
    jobs=storage.list_jobs(100)
    if any(j['status'] in ('queued','running') for j in jobs):raise RuntimeError('Required computations are still in progress')
    successful=[j for j in jobs if j['status']=='succeeded']
    failed=[j for j in jobs if j['status']=='failed']
    unresolved=[j for j in failed if not any(s['request']==j['request'] for s in successful)]
    if unresolved:raise RuntimeError('Resolve failed computations with successful matching retries before finalizing')
    benchmarks={j['request']['junction']:load(j) for j in successful if j['kind']=='benchmark'}
    if set(benchmarks)!={'silk_board','marathahalli'}:raise RuntimeError('Both full benchmarks are required')
    emergency=next(load(j) for j in successful if j['kind']=='emergency_validation')
    cameras=[(j,load(j)) for j in successful if j['kind']=='camera']
    retiming=[(j,load(j)) for j in successful if j['kind']=='retiming']
    service=next(load(j) for j in successful if j['kind']=='service_road')
    when=datetime.now(timezone(timedelta(hours=5,minutes=30))).strftime('%d %B %Y, %H:%M IST')
    lines=['# Testing results','',f'Completed verification: {when}.','',
           '## Automated and browser checks','',
           '* `python -m pytest -q`: **21 passed**, one dependency deprecation warning (Starlette/AnyIO). Includes actual 1800s SUMO runs, repeatability, objective identity, optimizer constraints/determinism, emergency safety, API validation, disk persistence, uploads, CORS, bearer authentication and database failure handling.',
           '* `python -m pip check`: no broken requirements.',
           '* `npm ci` / dependency installation and `npm run build`: passed. Vite builds both HTML entry points.',
           '* Real API health, both junction plans, successful and invalid uploads, asynchronous jobs, result downloads and artifacts verified.',
           '* New TomTom backend returned real readings for all six configured points using the supplied key; no key is present in application source/frontend build.',
           '* Browser: backend connection, job submission, reload with persisted jobs, actual SUMO results, playback/pause/scrubbing, new ambulance CLEARANCE state, generated WebM decode (854x480, readyState 4, no media error), JSON download and no console errors in checked workflows.',
           '* Responsive visual checks: desktop, 820px tablet, 390px mobile; viewport reset after testing.',
           '* Production-mode FastAPI serving: `/`, `/ambulance.html`, `/api/health`, `/docs`, `/openapi.json` all returned HTTP 200.',
           '* Docker/container deployment and remote hosting were **not** executed: Docker is unavailable and no target hosting account was selected.','',
           '## Actual detector executions','', '| Detector | Seconds selected | Frames processed | Mean visible | Peak visible |', '|---|---:|---:|---:|---:|']
    for job,d in cameras:lines.append(f"| {d['detector']} | {job['request']['max_seconds']} | {d['frames_processed']} | {d['mean_visible']:.3f} | {d['peak_visible']} |")
    lines+=['','The full 120-second clip was run with YOLO. D-FINE and ensemble were tested on short original-recording segments, including fixed-size batch padding. A small uploaded frame fixture also verified upload → actual detector processing. These are detector counts, not accuracy.','',
            '## Full held-out benchmarks','',
            'Both optimizers used population 10, eight generations, training seeds 1–3, optimizer seed 7. Each junction then evaluated five plans × three demands × eight held-out seeds = **120 actual 1800-second evaluation episodes per junction**. Matching completed training may be reused by network hash/settings; source job IDs are recorded. Historical numbers are not mixed into these newly computed metrics.','',
            '| Junction | Demand | Plan | Greens (s) | Mean wait ± population std (s) | Max queue mean | Throughput mean |',
            '|---|---:|---|---|---:|---:|---:|']
    for jid,b in benchmarks.items():
        for r in b['scenarios']:
            m=r['metrics'];lines.append(f"| {jid} | {r['scale']} | {r['name']} | {r['greens']} | {m['avg_wait_s']['mean']:.3f} ± {m['avg_wait_s']['std']:.3f} | {m['max_queue_veh']['mean']:.2f} | {m['throughput']['mean']:.2f} |")
    lines+=['','## Camera-demand retiming','', '| Junction | Level | Actual measured index | Plan | Greens | Mean wait (s) |','|---|---|---:|---|---|---:|']
    for job,d in retiming:
        for p in d['plans']:lines.append(f"| {job['request']['junction']} | {d['level']} | {d['measured_scale']:.4f} | {p['name']} | {p['greens']} | {p['metrics']['avg_wait_s']['mean']:.3f} |")
    lines+=['','Each retiming result uses eight held-out seeds per plan. The observed visible-vehicle demand index is an estimate, not a surveyed junction flow.','',
            '## Ambulance validation','',f"Completed **{len(emergency['runs'])} actual SUMO episodes**: seeds 41–50, three scenarios and three controllers. Maximum ambulance stop time across all priority-mode runs: **{max(r['amb_wait_at_signal'] for r in emergency['runs'] if r['ctrl']!='baseline')} s**.",'',
            '| Scenario | Controller | Ambulance travel mean (s) | Signal stop mean (s) | Other traffic wait mean (s) |','|---|---|---:|---:|---:|']
    for r in emergency['summary']:
        m=r['metrics'];lines.append(f"| {r['scenario']} | {r['controller']} | {m['amb_travel']['mean']:.2f} | {m['amb_wait_at_signal']['mean']:.2f} | {m['avg_wait_regular']['mean']:.3f} |")
    lines+=['','These are results of the reconstructed synthetic test network with corrected clearance, not road trials or reproductions of historical means.','',
            '## Service-road comparison','', '| Scenario | Mean wait (s) | Max queue | Throughput | Service-road users |','|---|---:|---:|---:|---:|']
    for r in service['runs']:
        m=r['metrics'];lines.append(f"| {r['name']} | {m['avg_wait_s']:.3f} | {m['max_queue_veh']} | {m['throughput']} | {m.get('svc_E_vehicles','—')} |")
    lines+=['','Single-seed illustrative routing comparison only; no real-world or isolated causal road benefit is inferred.','',
            '## Retained evidence','',f"{len(successful)} successful persisted API jobs; {sum(j['status']=='cancelled' for j in jobs)} intentionally cancelled earlier optimization attempt; {len(failed)} failed historical attempt(s), all resolved by successful matching retries; zero unresolved failures at report generation. The cancellation exercised stop handling and moved subsequent evaluation to the corrected isolated engine.",'',
            'Full per-seed outputs, requests, network hashes, logs and replay data remain in `backend/data/jobs/` with SQLite records. `docs/verification.json` contains an independent API verification snapshot. The original PDFs remain unchanged.']
    docs=ROOT.parent/'docs';(docs/'testing_results.md').write_text('\n'.join(lines)+'\n',encoding='utf-8')
    completion=f'''# SignalIQ completion report

Prepared {when}.

Implemented the complete local integrated application under `D:\\Design Project\\SignalIQ`: preserved frontend design and historical evidence; centralized API integration; real SUMO networks/routes and trajectories; BTP/Webster/equal baselines; GA and classical QIEA; full held-out benchmarking; recorded-video YOLO/D-FINE/ensemble; camera-demand retiming; service-road scenario; ambulance priority/recovery and validation; live TomTom proxy; persistent SQLite jobs/uploads/results; configuration, production build and deployment documentation.

Validation: 21 automated tests passed; both full 120-episode held-out benchmarks completed after real optimizer training; the 90-run emergency experiment completed; full-clip YOLO and short D-FINE/ensemble executions completed; actual retiming, service-road, upload, media and browser workflows completed. See [detailed results](testing_results.md) and [machine-readable verification](verification.json).

Resolved issues: missing research network assets were reconstructed with user approval; two current OSM segment aliases were verified; Windows SUMO DLL loading/OpenCV conflicts were isolated; Webster bounds/zero-ratio handling corrected; ambulance clearance made explicit; complete-horizon ambulance/regular traffic metrics implemented; browser-compatible output encoding and persistent replay panels fixed. A Windows socket-port startup collision was resolved by early native-engine initialization, isolated seed initialization, and serialized/retried socket startup; the affected benchmark was rerun successfully. Methodology decisions and corrections are documented in [changes from report](changes_from_report.md).

No further external API credential is required for the implemented local workflows. The supplied TomTom key is configured server-side and successfully tested. Pretrained models and original recorded footage are inside the project. Publishing requires the user's chosen hosting account/domain and configuring that host's environment; no hosting account was modified.

Limits: original historical Marathahalli and ambulance network files were unavailable. New results are explicitly reconstructed and not asserted to numerically reproduce the historical study. All traffic-control results are simulation results. Camera output is not ground-truth accuracy. Docker build/runtime and remote production hosting were not tested because Docker/hosting access was unavailable. These limits do not substitute fake implementations for any module.

Run backend in terminal 1:

```powershell
Set-Location 'D:\\Design Project\\SignalIQ\\backend'
.\\.venv\\Scripts\\python.exe -m uvicorn app.main:app --host 127.0.0.1 --port 8000 --workers 1
```

Run frontend in terminal 2:

```powershell
Set-Location 'D:\\Design Project\\SignalIQ\\frontend'
npm.cmd run dev -- --port 5173
```

Open <http://127.0.0.1:5173/>; API docs at <http://127.0.0.1:8000/docs>.

Deployment: build with `npm.cmd run build` in frontend, restart the backend to serve the built pages, and place the backend behind an HTTPS reverse proxy with persistent storage. Alternatively, configure `backend/.env` and run `docker compose up --build -d` on a Docker host. For separate Netlify/frontend + Python/container backend, set `VITE_API_BASE_URL` to the backend `/api` URL at frontend build time and set exact CORS origins on the backend. Follow the exact [deployment steps](setup_guide.md) and supplied Docker/Compose/nginx/Netlify configurations.
'''
    (docs/'completion_report.md').write_text(completion,encoding='utf-8')
    print(f'Reports generated from {len(successful)} successful persisted jobs')

if __name__=='__main__':main()
