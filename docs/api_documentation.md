# SignalIQ API

Base `/api`. JSON requests/responses. Optional `Authorization: Bearer <SIGNALIQ_API_TOKEN>` is required for all API endpoints when configured. Credentials for TomTom stay in the backend environment. Error response shape `{"detail": "message"}` or Pydantic's field-error array.

| Method | Path | Behavior |
|---|---|---|
| GET | `/health` | DB connection, dependency versions, networks, footage, configured integrations |
| GET | `/junctions` | Report phases, BTP/equal plans, bounds and reconstruction status |
| GET | `/plans/{junction}?scale=1` | Real Webster calculation and critical flow ratios |
| GET | `/study` | Explicitly historical published report/dashboard evidence |
| GET | `/study/replay` | Original published 420-frame ambulance replay |
| GET | `/traffic` | Six actual TomTom calls, individual errors, fetchedAt and 60s cache |
| POST | `/uploads` | Multipart `file`; validate video extension/decodability and max 250MB; returns source ID |
| POST | `/jobs` | Validate and persist computation; HTTP 202 with job ID/status |
| GET | `/jobs?limit=30` | Persisted jobs, newest first; max limit 100 |
| GET | `/jobs/{id}` | Status, request, progress, timestamps, message/error |
| POST | `/jobs/{id}/cancel` | Cancel pending/running computation; 409 for completed job |
| POST | `/jobs/{id}/retry` | Create a new computation from a failed/cancelled request; retain original history |
| GET | `/jobs/{id}/result` | Full JSON result download; 409 until successful |
| GET | `/jobs/{id}/artifacts/{name}` | Allowlisted `annotated.webm`, `counts.json`, `execution.log` |

Job state: queued → running → succeeded/failed/cancelled. Poll status every 1–2 seconds, then fetch result. Failures never return fabricated results. Queue-full requests return 429. Unknown resources return 404. Invalid inputs return 422, oversized uploads 413, missing auth 401.

## Job examples

```json
{"kind":"simulation","junction":"silk_board","plan":"btp","seed":101,"scale":1,"duration":1800}
```

Plans `btp`, `webster`, `equal`, `custom`; custom requires greens `[127,67,37]` (Silk Board) or two greens for Marathahalli, each integer in [7,140]. Scale [.05,2], seed [0,2147483647], duration [60,1800].

```json
{"kind":"optimization","junction":"marathahalli","algorithm":"ga","population":10,"generations":8}
```

Algorithm `ga` or `qiea`; training seeds fixed to 1–3, optimizer seed 7. Output includes plan, training fitness, convergence and a seed-101 check. Population [3,20], generations [1,20]. For full five-plan × three-demand × eight-held-out-seed validation use `{"kind":"benchmark","junction":"silk_board"}`; matching completed training may be reused only when network hash/settings agree.

```json
{"kind":"camera","source_id":"reference","detector":"ensemble","every":5,"max_seconds":120,"confidence":0.3,"line_y":0.88}
```

Source `reference` is the original recorded clip or use an upload UUID. Detectors `yolo`, `dfine` (Small), `dfine_nano` (Nano), `ensemble` (YOLO + Small). `/api/health` advertises supported IDs in `detectors`. Sampling [1,60] frames, seconds [1,120], confidence [.05,.95]. Output includes actual counts, tracks, crossings, timeline, 10-second profile, visible-demand index and annotated video artifact. No ground-truth accuracy is claimed.

```json
{"kind":"retiming","junction":"silk_board","camera_job_id":"COMPLETED_CAMERA_JOB_UUID","level":"low"}
```

Replace the illustrative UUID string with a real 32-character successful camera job ID. `level` is `low` or `surge`. Extracts minimum/maximum observed profile index, computes Webster and evaluates BTP/Webster/reported design GA plan on seeds 101–108. This is offline demand-level retiming.

```json
{"kind":"service_road","junction":"silk_board","seed":1,"svc_split":0.15}
```

Three actual runs: original network, ramp with no diverted flow, ramp with specified illustrative split [0,1]. Returns service-road users and trajectory replays.

```json
{"kind":"emergency","controller":"priority_rec","scenario":"asymmetric","seed":42}
```

Controller `baseline`, `priority_norec`, `priority_rec`; scenario `balanced`, `heavy`, `asymmetric`. Fixed 420s. Returns ambulance metrics, regular traffic waits, transitions, signal indices and trajectories. `{"kind":"emergency_validation"}` executes 90 episodes across all variants/scenarios/seeds 41–50 and reports means, population standard deviations and paired t statistics.

SUMO result metric names retain report conventions: `avg_wait_s`, `mean_queue_veh`, `max_queue_veh`, `inserted`, `throughput`. `avg_wait_s` is watched approach halting vehicle-seconds divided by inserted vehicles, not travel-time loss. Each run records its network hash, software version, settings and unfinished vehicle count.
