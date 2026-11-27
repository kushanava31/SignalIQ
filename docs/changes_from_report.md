# Implementation decisions and corrections

The report's Appendix 1 source governs implementation. No optimizer was replaced with a different method. QIEA remains a classical probability-angle evolutionary algorithm, not quantum computing.

| Source issue | Implemented behavior | Consequence |
|---|---|---|
| Introductory fixed-cycle language vs independently searched source greens | Follow the source bounds [7,140] without imposing a new fixed-sum constraint | Cycle length varies with candidate greens; yellow/pedestrian intervals remain fixed |
| Paper calls crossover BLX-alpha once; source uses one convex blend weight | Implement source convex blend, tournament 3, Gaussian sigma 8, mutation .3, elites 2 | Research behavior preserved |
| Paper's vehicle mix/dimensions differ from report source | Follow source mix and visible source vehicle settings | Do not combine inconsistent experiments |
| Webster source can exceed 140s (historical camera-surge plan 143s) and divides by zero at no demand | Clamp greens to stated [7,140] bounds and handle zero ratio | New bounded plans may differ from historical values |
| Source obtains average wait from watched edges, not every vehicle's integral across the whole network | Preserve approach halting vehicle-seconds / inserted denominator | Label the exact metric; include inserted/unfinished/throughput for interpretation |
| Original OSM network and import configuration absent | User-approved reconstruction from stored public OSM; preserve documented paths and map two segment aliases | Historical numerical equivalence is not established |
| Some screenshot source lines are clipped and the original runtime package is unavailable | Retain visible parameters, provide executable reconstructed source and record new results independently | Do not claim bit-for-bit reproduction, including Silk Board physics/results |
| Ambulance network XML absent | User-approved 300m-leg reconstruction using deployed replay, two lanes and left-hand traffic | New emergency measurements are separately labelled |
| Controller's yellow stage can be overwritten on the final tick; recovery/resume can switch conflicting greens directly | Explicit full three-second clearance state transitions, tested from recorded transitions | Intended safe-switch methodology preserved; new timing differs from historical prototype |
| Default accumulated-wait memory can forget earlier stops | Integrate regular-vehicle stopped time per second throughout emergency runs | Complete-horizon regular-traffic metric |
| Hardcoded SUMO executable paths/platform assumptions | Resolve official wheel executables; register Windows DLL directory; lazy engine loading and socket fallback | Actual SUMO on Windows without a system installation |
| OpenCV/SUMO native DLL conflict in one Windows process | Isolate jobs and avoid loading libsumo in the OpenCV API process | No substitute simulation engine |
| NumPy can also load incompatible Windows native libraries before SUMO; parallel socket startup can race for a port | Initialize libsumo before numerical libraries in each simulation worker and spawned seed process; serialize and retry socket startup | Both native and socket concurrent-seed paths have actual SUMO regression tests |
| Camera tracker can retain stale boxes | Count crossings only from current observations; annotate actual current detections | Avoid ghost boxes/crossings while retaining centroid matching logic |
| Original detection output codec can be unsupported by web browsers | Encode annotated output as VP8 WebM | Browser-playable actual detector output |
| Published frontend has embedded historical arrays and no compute API | Preserve evidence with provenance; separate actual jobs/results and API-fed charts | Historical values never presented as newly computed output |

Demand remains calibrated/estimated; no field counts or ground-truth camera accuracy were invented. Live TomTom estimates remain a separate display module. The application does not connect to CCTV, live signal controllers, V2X or quantum hardware; those are future work in the documents.
