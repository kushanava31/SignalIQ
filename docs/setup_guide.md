# Installation, operation and deployment

## This workspace

The project is `D:\Design Project\SignalIQ`. Python virtual environment, SUMO 1.27, ML dependencies, model weights, recorded footage and networks have been prepared. Keep the ignored `backend/.env` private.

Start backend:

```powershell
Set-Location 'D:\Design Project\SignalIQ\backend'
.\.venv\Scripts\python.exe -m uvicorn app.main:app --host 127.0.0.1 --port 8000 --workers 1
```

Start frontend in another terminal:

```powershell
Set-Location 'D:\Design Project\SignalIQ\frontend'
npm.cmd run dev -- --port 5173
```

Open <http://127.0.0.1:5173/>. Stop each server with Ctrl+C. Use one API worker; the application owns a separate persistent job worker. CPU jobs can take minutes. Closing the browser does not cancel them.

## Fresh Windows environment

Install Python 3.13 and Node 22+ from their official vendors. In backend:

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements-ml.txt
Copy-Item .env.example .env
.\.venv\Scripts\python.exe scripts/download_assets.py --models --dfine --footage
```

Edit `.env` with a TomTom Traffic API key. Never put that key into any `VITE_` variable. Weights are stored in `backend/models/weights`; recorded footage in `backend/data`. For strictly pinned dependency reproduction use `requirements-lock.txt` instead of `requirements-ml.txt` (tested on Windows/Python 3.13).

In frontend:

```powershell
npm.cmd ci
npm.cmd run build
```

No independent SUMO installation or SUMO_HOME configuration is required with the official `eclipse-sumo` wheel. The resolver finds bundled executables and registers DLLs on Windows. To use another installation set `SUMO_BINARY` and `NETCONVERT_BINARY` to absolute executable paths. Engine fallback `SIGNALIQ_SUMO_ENGINE=socket` still executes actual SUMO.

Networks are included. Regenerate from the stored OSM snapshot with:

```powershell
.\.venv\Scripts\python.exe scripts/prepare_networks.py
```

`--download` deliberately obtains a new OSM snapshot; it may change topology and therefore results. Preserve the previous snapshot and manifests when reproducing a study. Do not treat results from a new import as identical historical experiments.

## Linux / VM

Use Python 3.13, Node 22+ and an x86_64 Linux host. From backend:

```bash
python3.13 -m venv .venv
.venv/bin/python -m pip install -r requirements-ml.txt
cp .env.example .env
.venv/bin/python scripts/download_assets.py --models --dfine --footage
.venv/bin/python -m uvicorn app.main:app --host 127.0.0.1 --port 8000 --workers 1
```

From frontend run `npm ci && npm run build`. Restart the backend after building: it automatically serves `frontend/dist` at `/`. Use a process supervisor (systemd/container restart policy) and an HTTPS reverse proxy. The provided nginx configuration supports separate static serving and `/api` forwarding. Configure TLS/domain certificates using the host's normal tooling.

## Combined deployment with Docker

Docker is not installed on the task machine, so container build/run must be verified on the target host. The Dockerfile installs the complete ML stack, downloads official weights/footage if absent, builds the frontend and serves it with FastAPI.

1. Copy the SignalIQ directory to the host. `.dockerignore` excludes `.env`, venvs, dependencies, database and user job/upload data from build context.
2. Create `backend/.env` from its example and set `TOMTOM_API_KEY`, exact `CORS_ORIGINS`, and a strong random `SIGNALIQ_API_TOKEN`. The frontend's “Backend access token” field accepts this token; never embed it into the static build.
3. Run from project root:

```bash
docker compose up --build -d
docker compose logs -f signaliq
```

4. The app binds the host's loopback port 8000. Put your HTTPS reverse proxy in front of it. The named volume `signaliq-data` persists SQLite, jobs, uploads and original footage. Docker initializes an empty named volume from the image's existing `/app/data` contents.
5. Verify the dashboard, `/docs`, authenticated `/api/health`, an actual simulation job and a camera job on the target host. Hosting hardware needs enough RAM for TensorFlow; 4GB minimum, 8GB+ recommended for ensemble work. CPU-only operation is supported.
6. Back up the named volume. To update, rebuild and run `docker compose up --build -d`. Do not remove the volume during upgrades.

Use the provided Dockerfile for a long-lived VM/container service. Short-lived serverless functions are inappropriate for persistent SUMO/ML jobs. No cloud deployment has been performed in this task.

## Separate frontend and backend

1. Deploy the Python backend on a persistent VM/container with the above dependencies and data volume. Start one Uvicorn worker and configure HTTPS. Set `CORS_ORIGINS=https://your-frontend-domain` and the API token.
2. In frontend's hosting build environment set `VITE_API_BASE_URL=https://your-backend-domain/api`.
3. Set frontend root/base directory to `SignalIQ/frontend`, build command `npm ci && npm run build`, output directory `dist`. `frontend/netlify.toml` is supplied for Netlify.
4. Deploy the static frontend. Both `/` and `/ambulance.html` are real build entries. Provide the runtime bearer token through the UI if enabled.
5. Test actual jobs from the deployed frontend. Confirm the backend's CORS allowlist includes that exact frontend origin.

## Storage and operations

Schema version 1 initializes automatically; there is no external DB credential to supply. `SIGNALIQ_DATA_DIR` must point to persistent writable storage. Back up `signaliq.sqlite3` with its WAL/SHM files and job/upload folders, or stop the service before taking a filesystem copy. Interrupted running jobs are marked failed after restart; queued jobs continue. Never run two API instances against the same SQLite data directory.

Environment limits: `SIGNALIQ_MAX_UPLOAD_MB=250`, `SIGNALIQ_MAX_PENDING_JOBS=20`, `SIGNALIQ_JOB_TIMEOUT=7200`. Data is retained until an operator removes it; there is no automatic deletion. Video processing is offline and bounded to the selected first 120 seconds.

## Test commands

```powershell
Set-Location 'D:\Design Project\SignalIQ\backend'
.\.venv\Scripts\python.exe -m pip install -r requirements-dev.txt
.\.venv\Scripts\python.exe -m pytest -q
.\.venv\Scripts\python.exe -m pip check
Set-Location '..\frontend'
npm.cmd ci
npm.cmd run build
```

Tests use a separate temporary SQLite database and execute actual SUMO episodes. See `testing_results.md` for the runs performed during development and `completion_report.md` for remaining deployment limits.
