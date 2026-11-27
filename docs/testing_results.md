# Testing results

Completed verification: 27 November 2026, 22:24 IST.

## Automated and browser checks

* `python -m pytest -q`: **21 passed**, one dependency deprecation warning (Starlette/AnyIO). Includes actual 1800s SUMO runs, repeatability, objective identity, optimizer constraints/determinism, emergency safety, API validation, disk persistence, uploads, CORS, bearer authentication and database failure handling.
* `python -m pip check`: no broken requirements.
* `npm ci` / dependency installation and `npm run build`: passed. Vite builds both HTML entry points.
* Real API health, both junction plans, successful and invalid uploads, asynchronous jobs, result downloads and artifacts verified.
* New TomTom backend returned real readings for all six configured points using the supplied key; no key is present in application source/frontend build.
* Browser: backend connection, job submission, reload with persisted jobs, actual SUMO results, playback/pause/scrubbing, new ambulance CLEARANCE state, generated WebM decode (854x480, readyState 4, no media error), JSON download and no console errors in checked workflows.
* Responsive visual checks: desktop, 820px tablet, 390px mobile; viewport reset after testing.
* Production-mode FastAPI serving: `/`, `/ambulance.html`, `/api/health`, `/docs`, `/openapi.json` all returned HTTP 200.
* Docker/container deployment and remote hosting were **not** executed: Docker is unavailable and no target hosting account was selected.

## Actual detector executions

| Detector | Seconds selected | Frames processed | Mean visible | Peak visible |
|---|---:|---:|---:|---:|
| yolo | 1 | 5 | 6.000 | 6 |
| ensemble | 2 | 12 | 18.917 | 22 |
| dfine | 2 | 12 | 12.833 | 16 |
| ensemble | 2 | 12 | 18.917 | 22 |
| yolo | 120 | 720 | 10.292 | 19 |

The full 120-second clip was run with YOLO. D-FINE and ensemble were tested on short original-recording segments, including fixed-size batch padding. A small uploaded frame fixture also verified upload → actual detector processing. These are detector counts, not accuracy.

## Full held-out benchmarks

Both optimizers used population 10, eight generations, training seeds 1–3, optimizer seed 7. Each junction then evaluated five plans × three demands × eight held-out seeds = **120 actual 1800-second evaluation episodes per junction**. Matching completed training may be reused by network hash/settings; source job IDs are recorded. Historical numbers are not mixed into these newly computed metrics.

| Junction | Demand | Plan | Greens (s) | Mean wait ± population std (s) | Max queue mean | Throughput mean |
|---|---:|---|---|---:|---:|---:|
| marathahalli | 0.8 | BTP | [107, 97] | 33.526 ± 1.408 | 57.88 | 1129.62 |
| marathahalli | 0.8 | Webster | [68, 41] | 19.682 ± 1.055 | 33.88 | 1152.25 |
| marathahalli | 0.8 | Equal split | [102, 102] | 34.660 ± 1.401 | 59.88 | 1126.88 |
| marathahalli | 0.8 | GA | [83, 64] | 24.578 ± 1.089 | 43.50 | 1147.62 |
| marathahalli | 0.8 | QIEA | [60, 45] | 19.396 ± 0.925 | 36.00 | 1151.75 |
| marathahalli | 1.0 | BTP | [107, 97] | 36.611 ± 1.019 | 72.12 | 1414.50 |
| marathahalli | 1.0 | Webster | [68, 41] | 32.173 ± 3.795 | 59.88 | 1414.00 |
| marathahalli | 1.0 | Equal split | [102, 102] | 37.997 ± 1.270 | 74.12 | 1409.88 |
| marathahalli | 1.0 | GA | [83, 64] | 27.326 ± 1.088 | 57.38 | 1432.75 |
| marathahalli | 1.0 | QIEA | [60, 45] | 23.044 ± 1.922 | 49.88 | 1432.75 |
| marathahalli | 1.2 | BTP | [107, 97] | 42.199 ± 1.760 | 83.88 | 1671.00 |
| marathahalli | 1.2 | Webster | [68, 41] | 53.492 ± 3.389 | 91.12 | 1586.62 |
| marathahalli | 1.2 | Equal split | [102, 102] | 44.208 ± 0.866 | 84.25 | 1652.00 |
| marathahalli | 1.2 | GA | [83, 64] | 38.054 ± 3.392 | 80.38 | 1682.75 |
| marathahalli | 1.2 | QIEA | [60, 45] | 46.256 ± 5.608 | 84.00 | 1638.62 |
| silk_board | 0.8 | BTP | [127, 67, 37] | 55.177 ± 1.750 | 90.88 | 1552.75 |
| silk_board | 0.8 | Webster | [76, 41, 16] | 58.652 ± 3.600 | 101.75 | 1529.12 |
| silk_board | 0.8 | Equal split | [77, 77, 77] | 98.439 ± 4.463 | 161.50 | 1425.25 |
| silk_board | 0.8 | GA | [107, 63, 42] | 50.942 ± 1.408 | 84.00 | 1563.50 |
| silk_board | 0.8 | QIEA | [110, 58, 37] | 49.571 ± 1.647 | 83.62 | 1565.00 |
| silk_board | 1.0 | BTP | [127, 67, 37] | 77.820 ± 2.156 | 152.12 | 1896.62 |
| silk_board | 1.0 | Webster | [76, 41, 16] | 87.399 ± 5.125 | 184.00 | 1828.12 |
| silk_board | 1.0 | Equal split | [77, 77, 77] | 110.266 ± 2.088 | 181.00 | 1641.25 |
| silk_board | 1.0 | GA | [107, 63, 42] | 66.227 ± 2.462 | 135.12 | 1928.62 |
| silk_board | 1.0 | QIEA | [110, 58, 37] | 67.361 ± 2.295 | 129.50 | 1929.12 |
| silk_board | 1.2 | BTP | [127, 67, 37] | 122.734 ± 6.644 | 283.25 | 2047.62 |
| silk_board | 1.2 | Webster | [76, 41, 16] | 135.129 ± 6.931 | 283.50 | 1958.75 |
| silk_board | 1.2 | Equal split | [77, 77, 77] | 116.152 ± 4.158 | 203.88 | 1830.00 |
| silk_board | 1.2 | GA | [107, 63, 42] | 111.303 ± 5.935 | 248.25 | 2064.12 |
| silk_board | 1.2 | QIEA | [110, 58, 37] | 124.494 ± 5.793 | 270.62 | 2054.75 |

## Camera-demand retiming

| Junction | Level | Actual measured index | Plan | Greens | Mean wait (s) |
|---|---|---:|---|---|---:|
| silk_board | low | 0.4453 | BTP | [127, 67, 37] | 47.116 |
| silk_board | low | 0.4453 | Webster retimed | [23, 13, 7] | 16.162 |
| silk_board | low | 0.4453 | Reported GA design plan | [110, 62, 38] | 43.309 |
| marathahalli | surge | 1.3490 | BTP | [107, 97] | 49.753 |
| marathahalli | surge | 1.3490 | Webster retimed | [140, 86] | 57.993 |
| marathahalli | surge | 1.3490 | Reported GA design plan | [65, 46] | 58.118 |
| silk_board | low | 0.4453 | BTP | [127, 67, 37] | 47.116 |
| silk_board | low | 0.4453 | Webster retimed | [23, 13, 7] | 16.162 |
| silk_board | low | 0.4453 | Reported GA design plan | [110, 62, 38] | 43.309 |

Each retiming result uses eight held-out seeds per plan. The observed visible-vehicle demand index is an estimate, not a surveyed junction flow.

## Ambulance validation

Completed **90 actual SUMO episodes**: seeds 41–50, three scenarios and three controllers. Maximum ambulance stop time across all priority-mode runs: **0 s**.

| Scenario | Controller | Ambulance travel mean (s) | Signal stop mean (s) | Other traffic wait mean (s) |
|---|---|---:|---:|---:|
| balanced | baseline | 61.40 | 22.30 | 7.665 |
| balanced | priority_norec | 32.50 | 0.00 | 7.395 |
| balanced | priority_rec | 32.50 | 0.00 | 7.064 |
| heavy | baseline | 63.60 | 23.00 | 7.915 |
| heavy | priority_norec | 34.80 | 0.00 | 8.092 |
| heavy | priority_rec | 34.80 | 0.00 | 8.209 |
| asymmetric | baseline | 58.30 | 21.50 | 7.939 |
| asymmetric | priority_norec | 30.90 | 0.00 | 8.569 |
| asymmetric | priority_rec | 30.90 | 0.00 | 7.789 |

These are results of the reconstructed synthetic test network with corrected clearance, not road trials or reproductions of historical means.

## Service-road comparison

| Scenario | Mean wait (s) | Max queue | Throughput | Service-road users |
|---|---:|---:|---:|---:|
| Original 8-edge | 75.853 | 140 | 1919 | — |
| Ramp, no service flow | 75.369 | 132 | 1927 | 0 |
| Ramp, illustrative split | 76.532 | 143 | 1886 | 18 |

Single-seed illustrative routing comparison only; no real-world or isolated causal road benefit is inferred.

## Retained evidence

Final production restart retained all 19 prior jobs. A subsequent custom-green 60-second simulation completed successfully, bringing the total to 20 persisted records. The built application rendered the retained benchmark tables and both real-data charts with no console errors. Annotated-video range requests returned HTTP 206, and the refreshed TomTom panel returned six successful live readings.

18 successful persisted API jobs; 1 intentionally cancelled earlier optimization attempt; 1 failed historical attempt(s), all resolved by successful matching retries; zero unresolved failures at report generation. The cancellation exercised stop handling and moved subsequent evaluation to the corrected isolated engine.

Full per-seed outputs, requests, network hashes, logs and replay data remain in `backend/data/jobs/` with SQLite records. `docs/verification.json` contains an independent API verification snapshot. The original PDFs remain unchanged.
