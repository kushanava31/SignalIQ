# Research algorithm coverage

The project report is the primary implementation reference. The conference paper's
RCGA and the report's GA refer to the same real-coded optimizer. The implementation
retains the report source's convex blend crossover, integer rounding, objective,
constraints and random seeds; it does not replace them with a different optimizer.

The dashboard's Algorithms navigation opens 18 method/component cards. Each card
configures the existing working form, leaving the user to review inputs and submit.
Integrated components run inside their associated workflows.

| Study method | Executable implementation | Dashboard workflow |
| --- | --- | --- |
| RCGA / GA: tournament, blend, Gaussian mutation, elitism | backend/algorithms/optimizers.py: ga | Offline optimization → RCGA / GA |
| QIEA: six-bit angle encoding, observation, rotation, flips | backend/algorithms/optimizers.py: qiea | Offline optimization → QIEA |
| BTP, Webster, equal split | backend/algorithms/baselines.py | SUMO simulation → Signal plan |
| YOLOv4-tiny and NMS | backend/services/camera.py: Yolo | Recorded video → YOLO |
| D-FINE Small | backend/services/camera.py: DFine | Recorded video → D-FINE small |
| D-FINE Nano comparison variant (report PDF p.32) | backend/services/camera.py: DFine | Recorded video → D-FINE nano |
| YOLO + D-FINE Small union and IoU deduplication | backend/services/camera.py: merge_dets, process | Recorded video → Ensemble |
| Centroid association, track expiry, line crossings | backend/services/camera.py: Tracker, process | Integrated into recorded video processing |
| Normalized ten-second visible-demand bins | backend/services/camera.py: process | Detection results → demand profile |
| Offline camera-driven retiming | backend/services/experiments.py | Camera-demand retiming |
| Krauss microscopic simulation and halting-time objective | backend/algorithms/simulate.py | SUMO simulation and optimizer evaluation |
| Shortest-path routing and service-road split | backend/algorithms/junctions.py | Service-road comparison |
| Fixed-time ambulance baseline | backend/algorithms/emergency.py | Ambulance → Baseline |
| Position-triggered priority, safe yellow, green hold | backend/algorithms/emergency.py | Ambulance → Priority only |
| Queue-aware bounded recovery | backend/algorithms/emergency.py | Ambulance → Priority + recovery |
| Paired t statistic, mean and standard deviation | backend/services/experiments.py | Full ambulance validation / full benchmark |

QIEA executes classically. Literature references and proposed future extensions
are distinguished from methods actually used in these experiments. Current network
reconstruction and historical-result limitations remain described in provenance.md.

## Changes and verification on 27 November 2026

- Added the algorithm catalog and explicit RCGA naming without replacing existing algorithms.
- Added validated `detector: dfine_nano` API input, local Nano model loading,
  model-preset provenance and checksums, download support and Docker asset installation.
- Preserved `dfine` as Small and `ensemble` as YOLO plus Small.
- Downloaded `dfine_nano_coco` and saved it in backend/models/weights.
- Actual Nano inference: two seconds of the original recording, every fifth frame,
  12 sampled frames, mean visible count 10.4167; JSON and annotated WebM saved in
  backend/data/verification/dfine_nano. These are detector outputs, not accuracy estimates.
- Nano model SHA-256: `305e47be7e2007eea751180aa77b1b3751cc8d993e3e9611fa3dd64eb4f0b4b4`.
- Full backend suite: 24 passed before the final capability/API test was added.
  Focused camera suite afterward: 4 passed, including Nano job submission and capability discovery.
- Production build passed. Browser verified 18 cards and Webster, QIEA and recovery selectors;
  no browser console errors were reported during that check.

The running backend predates this update. Its active benchmark and queued camera /
retiming work were left running. Once they finish, stop the existing backend in its
terminal with Ctrl+C and restart it:

```powershell
Set-Location 'D:\Design Project\SignalIQ\backend'
.\.venv\Scripts\python.exe -m uvicorn app.main:app --host 127.0.0.1 --port 8000 --workers 1
```

The frontend detects older backend capabilities and explains the required restart
if Nano is submitted before the updated backend has been loaded.

Fresh installations can fetch the additional model with:

```powershell
.\.venv\Scripts\python.exe scripts/download_assets.py --dfine-nano
```
