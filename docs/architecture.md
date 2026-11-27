# SignalIQ architecture

```mermaid
flowchart LR
    Browser[Preserved dashboard + job controls] --> API[FastAPI]
    API --> Store[(Persistent SQLite + artifacts)]
    API --> Queue[Durable job queue]
    Queue --> Worker[Isolated computation worker]
    Worker --> SUMO[SUMO / TraCI + seed processes]
    Worker --> Camera[YOLO / D-FINE recorded inference]
    SUMO --> Store
    Camera --> Store
    API --> TomTom[TomTom live road speeds]
    Store --> API
    API --> Browser
```

Frontend: preserve the deployed HTML/CSS/Canvas interface, modular JavaScript with Vite production build. A centralized fetch service uses `/api` through the development proxy or an environment-configured backend URL. Historical published evidence is separate from newly executed jobs. Every new result records parameters, software versions and network SHA-256.

Backend: Python FastAPI REST API, validated request models, persistent SQLite job/result storage on disk, and a single durable job queue. SQLite is application infrastructure for job persistence (the report specifies no database). Jobs run in isolated subprocesses; independent training and held-out seeds can use three child processes with ordered result collection. Each process owns its libsumo state, and route files are isolated by job/seed. No credentials enter client bundles.

Research modules: junction definitions and network generator; SUMO/TraCI runner; BTP/Webster/equal baselines; GA and QIEA optimizers; held-out evaluation; recorded-video YOLO/D-FINE processing and centroid tracking; service-road variant; emergency controller. Missing research assets must produce explicit actionable errors, never alternate synthetic inputs.

API modules: health/capability inspection; junction metadata and plans; asynchronous simulation, optimization, benchmark, camera, retiming and emergency jobs; persisted job listing/detail/download; historical study evidence; TomTom live flow. Uploads stored by UUID, checked and bounded; workers accept only server-selected file IDs, never arbitrary client filesystem paths.

Production: container image for Python/SUMO backend, persistent data volume, separate static frontend served by nginx with `/api` proxy. API can also serve the built frontend for a combined deployment. API token configured for public compute endpoints, explicit CORS allowlist, upload/job limits. Local development binds loopback. Health distinguishes service availability from external integration readiness.
