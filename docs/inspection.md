# Research inspection

Inspected all 61 pages of `final report.pdf`, all 7 pages of `SignalIQ_Paper_updated.pdf`, and all 28 embedded source screenshots in report PDF pages 41–57. Original PDFs remain unchanged. Inspected the deployed root page, its CSS/JavaScript, both recorded-video controls, demand plot, tables, ambulance canvas replay and live traffic response.

## Source precedence and methodology

The report and its Appendix 1 code are the primary reference. Its vehicle proportions are bike .3988, car .4535, bus .0730, auto .0371, truck .0367; these sum to 1.0001 due to source rounding. Retain those values for reproduction rather than the paper's different 42/34/14/6/4 mix. Vehicle dimensions also follow source code.

The implementation optimizes independently bounded greens [7,140] seconds. Yellow is 3 seconds per phase and exclusive pedestrian clearance is fixed. Despite introductory fixed-cycle prose, the source searches cycle length as well as splits. GA uses integer rounding after real-coded crossover/mutation; use source behavior. Crossover is a single convex blend, not the BLX-alpha extrapolation named once in the paper. Population 10, generations 8, training seeds 1–3, optimizer RNG seed 7, held-out seeds 101–108, duration 1800 seconds. QIEA uses 6 bits, rotation .05*pi and flip probability .01 on classical hardware.

Objective in the code is approach-edge halting vehicle-seconds / inserted vehicles, including vehicles still in the network at the horizon. Watch upstream chains up to six edges. Report this precise metric rather than describing it as all-network waiting time. No road control or quantum hardware is present.

Webster uses 1500 veh/hour/lane, critical phase ratios, cycle clamp [60,250], saturation fallback at Y >= .9, minimum green 7. The source lacks maximum-green clamping and reports a 143-second Marathahalli camera-surge green, which conflicts with its 140-second stated bound. Enforce the stated bound for new results and retain historical results as historical.

## Existing deployment inventory

Single static HTML dashboard with dark #0b0f14 background, #121924 cards, #2dd4bf accent, system typography, 1080px maximum content width. Seven sections: camera, retiming, optimization, service road, emergency priority, live traffic, provenance. No login, database, navigation bar or editable simulation form exists. Root page embeds historical arrays and tables; ambulance page embeds 420 recorded simulation frames. Only live traffic calls a server function. Preserve historical evidence with explicit provenance; expose new computation through backend APIs and controls in the same visual language.

## Missing inputs requiring user response

* `networks/marathahalli.net.xml` and original OSM input/import configuration are referenced but absent. Exact IDs and movement definitions are available, geometry is not. Do not synthesize replacement geometry.
* Original ambulance `net.nod.xml` / `net.edg.xml` absent; source describes two lanes and left-hand traffic but omits coordinates. Deployed replay suggests 300m legs; that is evidence, not authorization to change the experiment.
* Full source files would recover text clipped at the right edge of some code screenshots and original result JSON, raw camera footage, detector weights and source/licence metadata.
* TomTom credential is required for an independent live backend. Do not extract secrets from the existing deployment.
* SUMO and ML packages are absent from active Python. Installation question submitted before installing project dependencies, per user instruction.

Future-work items (MARL, live CCTV, V2X, physical signal controllers, training new detectors) are not current implementation requirements in the report.
