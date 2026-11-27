# SignalIQ backend

FastAPI API with SQLite persistence, bounded asynchronous jobs and isolated Python workers. Real research modules are in `algorithms` and `services`. No in-memory replacement for stored jobs or results.

```powershell
.\.venv\Scripts\python.exe -m pip install -r requirements-ml.txt
.\.venv\Scripts\python.exe -m uvicorn app.main:app --host 127.0.0.1 --port 8000 --workers 1
```

Existing `.venv` is ready on the task machine. For a fresh environment create it with `python -m venv .venv`, copy `.env.example` to `.env`, configure credentials, and run `scripts/download_assets.py --models --dfine --dfine-nano --footage`. Networks are supplied; `scripts/prepare_networks.py` rebuilds them from source generators and stored OSM.

Interactive API documentation at `/docs`; schema at `/openapi.json`. SQLite initializes schema version 1 automatically on startup. Interrupted jobs become failed with a clear message on restart; queued jobs resume. Files live in `data/jobs/<id>` and `data/uploads`. Back up the database and these directories together. Authentication is optional for loopback development and should be configured before public deployment.

The default compute timeout is 7200s; upload cap 250MB; queue cap 20. Override in `.env`. One job runs at a time; independent training/evaluation seeds use up to three isolated processes (`SIGNALIQ_TRAINING_PROCESSES`, set 1 for serial evaluation). Seed order and optimizer behavior are unchanged. On Windows, simulation workers register bundled SUMO DLLs; socket TraCI remains an actual-SUMO fallback when native libraries conflict. `SIGNALIQ_SUMO_ENGINE=socket` forces that path.

Optional `requirements-ml.txt` is required for D-FINE/ensemble; YOLO-only simulation installations can use `requirements.txt`. `requirements-lock.txt` records the fully tested environment. Run tests using `.\.venv\Scripts\python.exe -m pytest -q`.
