# SignalIQ completion report

Prepared 27 November 2026, 22:24 IST.

Implemented the complete local integrated application under `D:\Design Project\SignalIQ`: preserved frontend design and historical evidence; centralized API integration; real SUMO networks/routes and trajectories; BTP/Webster/equal baselines; GA and classical QIEA; full held-out benchmarking; recorded-video YOLO/D-FINE/ensemble; camera-demand retiming; service-road scenario; ambulance priority/recovery and validation; live TomTom proxy; persistent SQLite jobs/uploads/results; configuration, production build and deployment documentation.

Validation: 21 automated tests passed; both full 120-episode held-out benchmarks completed after real optimizer training; the 90-run emergency experiment completed; full-clip YOLO and short D-FINE/ensemble executions completed; actual retiming, service-road, upload, media and browser workflows completed. See [detailed results](testing_results.md) and [machine-readable verification](verification.json).

Resolved issues: missing research network assets were reconstructed with user approval; two current OSM segment aliases were verified; Windows SUMO DLL loading/OpenCV conflicts were isolated; Webster bounds/zero-ratio handling corrected; ambulance clearance made explicit; complete-horizon ambulance/regular traffic metrics implemented; browser-compatible output encoding and persistent replay panels fixed. A Windows socket-port startup collision was resolved by early native-engine initialization, isolated seed initialization, and serialized/retried socket startup; the affected benchmark was rerun successfully. Methodology decisions and corrections are documented in [changes from report](changes_from_report.md).

No further external API credential is required for the implemented local workflows. The supplied TomTom key is configured server-side and successfully tested. Pretrained models and original recorded footage are inside the project. Publishing requires the user's chosen hosting account/domain and configuring that host's environment; no hosting account was modified.

Limits: original historical Marathahalli and ambulance network files were unavailable. New results are explicitly reconstructed and not asserted to numerically reproduce the historical study. All traffic-control results are simulation results. Camera output is not ground-truth accuracy. Docker build/runtime and remote production hosting were not tested because Docker/hosting access was unavailable. These limits do not substitute fake implementations for any module.

Run backend in terminal 1:

```powershell
Set-Location 'D:\Design Project\SignalIQ\backend'
.\.venv\Scripts\python.exe -m uvicorn app.main:app --host 127.0.0.1 --port 8000 --workers 1
```

Run frontend in terminal 2:

```powershell
Set-Location 'D:\Design Project\SignalIQ\frontend'
npm.cmd run dev -- --port 5173
```

Open <http://127.0.0.1:5173/>; API docs at <http://127.0.0.1:8000/docs>.

Deployment: build with `npm.cmd run build` in frontend, restart the backend to serve the built pages, and place the backend behind an HTTPS reverse proxy with persistent storage. Alternatively, configure `backend/.env` and run `docker compose up --build -d` on a Docker host. For separate Netlify/frontend + Python/container backend, set `VITE_API_BASE_URL` to the backend `/api` URL at frontend build time and set exact CORS origins on the backend. Follow the exact [deployment steps](setup_guide.md) and supplied Docker/Compose/nginx/Netlify configurations.

Development/verification servers were stopped after testing. Use the commands above to start the application. The temporary inspection folder and failed benchmark artifacts were subsequently moved to the Recycle Bin at the user's request. The failed job entry was removed from application history; successful benchmarks were preserved.
