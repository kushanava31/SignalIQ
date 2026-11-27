# SignalIQ frontend

Vite, modular JavaScript, HTML5 Canvas. Preserves original deployed colors, system typography, cards, section order, recorded media, published tables and ambulance replay. New job controls use the same style.

```powershell
npm.cmd ci
npm.cmd run dev -- --port 5173
npm.cmd run build
```

Development `/api` requests proxy to `http://127.0.0.1:8000`. For a separate backend set `VITE_API_BASE_URL=https://your-backend.example/api` at build time. This value is public; never put API secrets in frontend environment variables.

`services/api.js` centralizes requests, timeouts, errors, uploads and downloads. Optional backend bearer token is supplied by the user and stored only for the browser session. `components/charts.js` renders real returned series; `components/twin.js` renders actual SUMO vehicle/road/signal trajectories. `src/replay.js` reuses the original ambulance visualization with backend results. `public` holds original published video/map assets, with provenance documented separately.

`index.html` and `ambulance.html` are build entry points. Frontend deployment needs a backend supporting long-running compute jobs; static hosting alone does not execute SUMO or detection.
