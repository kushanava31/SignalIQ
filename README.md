# SignalIQ

Integrated Bengaluru signal-timing research application: preserved SignalIQ v2 dashboard, real SUMO 1.27 simulation, BTP/Webster/equal baselines, GA, quantum-inspired EA, recorded-video YOLOv4-tiny/D-FINE ensemble, offline camera-demand retiming, service-road scenario, ambulance priority/recovery and live TomTom road speeds.

The project lives entirely in this directory. Frontend and backend are separate. Original research PDFs are unchanged. Marathahalli and the synthetic ambulance network were reconstructed with user approval because original network files were unavailable. Historical study evidence and new computations are labelled separately; matching historical numbers is not claimed.

## Demo

### Camera-measured demand

![Recorded Trinity Circle traffic and measured vehicle demand profile](docs/images/camera-demand.png)

### Demand-aware signal retiming

![SUMO evaluation comparing fixed-time and camera-retimed signal plans](docs/images/demand-retiming-results.png)

### Ambulance priority and queue recovery

![SignalIQ ambulance-priority and queue-recovery simulation](docs/images/ambulance-priority-recovery.png)

### Silk Board service-road scenario

![Simplified Silk Board simulation network with a ramp and service-road segment](docs/images/silk-board-scenario.png)

### Bengaluru road-speed estimates

![TomTom estimated traffic speeds at six Bengaluru locations](docs/images/live-traffic-speeds.png)

## Run on this Windows workspace

Backend, terminal 1:

```powershell
Set-Location 'D:\Design Project\SignalIQ\backend'
.\.venv\Scripts\python.exe -m uvicorn app.main:app --host 127.0.0.1 --port 8000
```

Frontend, terminal 2:

```powershell
Set-Location 'D:\Design Project\SignalIQ\frontend'
npm.cmd run dev -- --port 5173
```

Open <http://127.0.0.1:5173/>. API documentation: <http://127.0.0.1:8000/docs>. Existing environment and weights are installed. The supplied TomTom key is in ignored `backend/.env`; it is never embedded in frontend code.

## Fresh installation

Use Python 3.13 and Node 22 or later. From `backend`:

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements-ml.txt
Copy-Item .env.example .env
.\.venv\Scripts\python.exe scripts/download_assets.py --models --dfine --footage
```

Edit `.env` to set the TomTom key. Checked-in SUMO networks already exist. To regenerate them from the stored OSM snapshot:

```powershell
.\.venv\Scripts\python.exe scripts/prepare_networks.py
```

From `frontend`, run `npm.cmd ci`. See [setup guide](docs/setup_guide.md) for Linux and deployment.

## Workflows

* Process the original recorded Trinity Circle video or upload a supported video. Choose YOLO, D-FINE small, or their IoU-deduplicated ensemble. Download JSON and annotated WebM; inspect actual demand bins.
* Select a successful camera job to retime at its measured low/surge demand index. Each plan is evaluated on seeds 101–108.
* Run a BTP, Webster, equal or custom SUMO plan. Inspect wait/queue/throughput and interactive vehicle trajectories.
* Train GA or QIEA on seeds 1–3. Defaults match report experiment settings: population 10, generations 8, RNG seed 7. QIEA is classical, quantum-inspired optimization.
* Full benchmark trains both solvers and evaluates five plans × three demand levels × eight held-out seeds. Completed identical-network training may be reused with source job IDs recorded.
* Compare original Silk Board with the real-coordinate ramp/service-road chain and an explicitly illustrative routing split.
* Run baseline/priority/recovery ambulance control or the complete 90-run validation on the reconstructed synthetic junction.
* View actual TomTom estimated speeds at six points, with provider failures and retrieval times shown.
* Jobs, parameters, logs and results persist in disk-backed SQLite plus per-job artifact directories. Cancel jobs and retrieve prior results after restart.

## Verification and documentation

```powershell
Set-Location 'D:\Design Project\SignalIQ\backend'
.\.venv\Scripts\python.exe -m pytest -q
Set-Location '..\frontend'
npm.cmd run build
```

See [testing results](docs/testing_results.md), [completion report](docs/completion_report.md), [API documentation](docs/api_documentation.md), [architecture](docs/architecture.md), [inspection findings](docs/inspection.md), and [data/asset attribution](docs/provenance.md).

## Deploy

Build the frontend with `npm.cmd run build`; run the backend as above after building and it also serves `frontend/dist`. For a combined container deployment: `docker compose up --build -d` from this directory. Set a strong `SIGNALIQ_API_TOKEN` and exact `CORS_ORIGINS` before exposing compute APIs. Use one Uvicorn worker per database and a persistent data volume. Separate Netlify frontend + VM/container backend instructions are in [setup guide](docs/setup_guide.md). No production hosting account or deployment was modified.

See [research algorithm coverage](docs/algorithm_coverage.md) for every implemented study method, the D-FINE Nano addition, and verification details.
