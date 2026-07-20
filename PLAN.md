# Geospatial Intelligence Platform — Build Guide (Initial Stage)

A living document capturing what we decided in the initial discussion: what the project
is, the tech stack, the step-by-step building blocks, and the resources to build from.

---

## 1. What this project is

An **extensible, modular geospatial platform** — not a single app, but a thin shared core
that many "feature modules" plug into. The first two modules ship the value:

- **Rooftop Solar Potential** — a user selects an area; the system finds building
  rooftops, pulls solar-radiation data, and estimates how much solar energy each roof
  could generate (daily/annual kWh) plus a rough payback, shown on an interactive map
  with charts. *(This is the original problem statement.)*
- **Earth-Observation (EO) Analyst** — a natural-language interface: ask
  "how has green cover around Jamshedpur changed since 2019?" or "which rooftops here
  are best for solar?" and an LLM agent answers by running real geospatial analysis.

Later modules (flood/hazard exposure, methane/emissions, land-use change) are just new
wiring on the same core — that's the whole point of building a *platform*, not two
one-off tools.

**Dual goal:** (1) a genuinely useful public tool people can actually use, and
(2) a strong portfolio/resume project that demonstrates geospatial + AI-agent + ML
engineering.

**Scope of the first version:** one city/region — **Jamshedpur / NE India** — kept small
on purpose so the whole pipeline works end-to-end before widening coverage.

---

## 2. The core design principle

Two decisions shape everything and are the reason this is more than a demo:

1. **Catalog, don't mirror.** You cannot (and shouldn't) store "all public spatial data" —
   it's petabytes and it goes stale. Instead you *index* what exists (via STAC), *fetch
   on demand* the exact area/time a user asks for, *cache* the result, and let
   Google Earth Engine do the heavy pixel compute server-side. "Holds everything public"
   becomes "knows about everything public and can pull any slice fast."

2. **The agent never freehand-writes geospatial code — it only calls a validated tool
   library.** Published research shows LLM agents wired directly to Earth-Engine fail
   badly (one benchmark: ~33% accuracy, generated code failing to run more than half the
   time). The fix — and your main value-add — is a library of *pre-tested* functions the
   agent selects from, plus guardrails and a human-in-the-loop review path. This is the
   "I come in where AI falls short" part of the project.

---

## 3. Architecture (six layers)

Requests flow **down**; results flow back **up**.

```
┌───────────────────────────────────────────────────────────┐
│  Web app & API        Streamlit map · dashboards · reports │   (entry point)
├───────────────────────────────────────────────────────────┤
│  Agent orchestration  planner · guardrails · human-in-loop │  ← you own this
├───────────────────────────────────────────────────────────┤
│  Feature modules      [Solar] [EO analyst] [future…]       │   (pluggable)
├───────────────────────────────────────────────────────────┤
│  Processing core      validated tool library + ML models   │  ← you own this
├───────────────────────────────────────────────────────────┤
│  Ingestion & catalog  STAC index · fetch-on-demand · cache │
├───────────────────────────────────────────────────────────┤
│  Public data sources  Sentinel · Landsat · footprints ·    │   (foundation)
│                        solar · hazards                      │
└───────────────────────────────────────────────────────────┘
```

The two layers you own — the **processing core** (validated tools) and the **agent
guardrails** — are where the project lives or dies. Everything above and below is mostly
plumbing to existing services.

---

## 4. Tech stack (decided)

**Language:** Python-native throughout.

| Concern            | Choice                                | Why |
|--------------------|---------------------------------------|-----|
| Backend / tool API | **FastAPI**                           | Serves the core tools + modules to any frontend |
| Frontend           | **React** + **react-leaflet** (native click-drag rectangle draw, no `leaflet-draw` — its ESM build breaks under Vite/Rolldown) | Draw-AOI map + dashboards, built once, no Streamlit throwaway |
| Earth data + compute | **Google Earth Engine** (`earthengine-api`, `geemap`) | Cloud-side pixel compute; you store almost nothing |
| Vector / raster ops | `geopandas`, `shapely`, `rasterio`/`rioxarray`, `xarray` | Standard Python geospatial toolkit |
| Catalog / index    | **STAC** (`pystac-client`) + **DuckDB** (spatial ext.) | Light index/cache for one city; swap to PostGIS later |
| Agent layer        | **LangGraph** (LangChain)             | Supervisor + tool-calling, state machine, guardrails |
| LLM                | **Groq API — Llama 3.3 70B Versatile** | Fast, free-tier-friendly inference; planning + reporting, not raw geo-code |
| Deploy (backend)   | Render / Railway / Fly.io             | Free tier, hosts FastAPI |
| Deploy (frontend)  | Vercel / Netlify                      | Free tier, hosts the React app |

The key architectural win: **FastAPI holds all the logic; React is just the face on top.**
You never rebuild the analysis when the UI changes.

---

## 5. The module contract (heart of the framework)

Every feature is the same shape. A module **only composes registered core tools** — it
never touches raw data or writes ad-hoc Earth-Engine code.

```python
from typing import Protocol
from dataclasses import dataclass

class Module(Protocol):
    id: str                       # "solar", "eo_analyst"
    name: str
    required_tools: list[str]     # ["get_footprints", "get_irradiance"]
    def run(self, aoi: "AOI", params: dict) -> "ModuleResult": ...

@dataclass
class ModuleResult:
    geojson: dict                 # features to draw on the map
    stats: dict                   # numbers for the dashboard
    layers: list[str]             # rasters/tiles to display
    provenance: dict              # which sources + dates were used
```

Register modules in one place; both the Streamlit UI and the agent discover available
modules from that registry. That's why Solar and the EO Analyst share a spine — the Solar
module calls `get_footprints(aoi)` and `estimate_solar_potential(...)`, and when someone
asks the agent "which rooftops are best for solar?", it resolves to the *same* tools.

Every tool in the core follows a mini-contract too: **typed input/output, at least one
unit test, and a sanity check** (e.g. reject zero-area or in-water footprints). "Validated"
is not optional decoration — it's the product.

---

## 6. API design — Solar module (Phase 1-2 concrete spec)

Two separate concerns, kept as two endpoint families so the same shape works for every
future module (including the EO Analyst agent in Phase 3):

**1. AOI preview — footprints only, for map rendering**
```
POST /api/aoi
  body:  { "geometry": <GeoJSON polygon/rectangle> }
  → runs get_footprints(aoi) only (cached in DuckDB, keyed by normalized AOI hash/geohash)
  → returns: { "aoi_id": "...", "footprints": <GeoJSON FeatureCollection>, "provenance": {...} }
```
Frontend draws the AOI, POSTs it here, renders the returned footprints so the user can then
click/select the specific building polygon(s) they want estimated.

**2. Module run — generic, async, shared by every module (incl. the agent)**
```
POST /api/modules/{module_id}/run          e.g. module_id = "solar"
  body:  { "aoi_id": "...", "building_ids": [...] | null, "params": {...} }
  → validates input, enqueues a background job, returns immediately:
  → returns: { "job_id": "..." }

GET  /api/jobs/{job_id}
  → returns: { "status": "pending"|"done"|"error", "result": <ModuleResult> | null }
```
Rationale: fetching footprints + calling an external irradiance API isn't instant, so the
run endpoint never blocks — it returns a job id and the frontend polls. This is the *same*
endpoint shape the LangGraph agent will call in Phase 3, so Solar and EO Analyst share one
calling convention from day one instead of Solar getting a bespoke `/api/location` route.

**Performance: grid-cache irradiance, don't call per-building**
PVGIS/NASA POWER values barely change over a few hundred meters. Snap each building
centroid to a coarse grid cell (~200-300 m), call the irradiance API once per unique cell,
and reuse the value across every building in that cell. Cache cell → irradiance in DuckDB.
This avoids O(buildings) external API calls (slow + rate-limited) for AOIs with many roofs.

**Validation & provenance, enforced inside the tools (not the endpoint)**
- `get_footprints` rejects zero-area / clearly-invalid polygons before they ever reach the
  frontend map — the module contract's "sanity check" requirement (§5), applied here so a
  user can never "confirm" a garbage footprint into a nonsense estimate.
- Every `ModuleResult` carries `provenance`: source name + date for footprints, and which
  irradiance API (PVGIS or NASA POWER, with fallback noted) was used.

---

## 7. Step-by-step building blocks

### Phase 0 — Skeleton (get the shape right first)
- [ ] Repo + virtual env; `requirements.txt`.
- [ ] Folder layout: `core/tools/`, `core/catalog/`, `modules/`, `api/` (FastAPI),
      `frontend/` (React + Vite + react-leaflet).
- [ ] A `modules/registry.py` that lists available modules.
- [ ] React page with a `react-leaflet` map where the user **draws a rectangle** = the AOI,
      sent to the backend as GeoJSON.
- [ ] FastAPI running with a `/health` and a `/modules` endpoint, CORS enabled for the React
      dev server. *Nothing real yet — just the skeleton wired together.*

### Phase 1 — Catalog + first validated tools
- [ ] Authenticate Google Earth Engine (`earthengine authenticate`).
- [ ] `get_footprints(aoi)` → Google Open Buildings v3 (already covers NE India, so **no
      segmentation model needed for the MVP**).
- [ ] `get_irradiance(lat, lon)` → PVGIS API (returns estimated PV output per location with
      tilt/azimuth assumptions).
- [ ] `estimate_solar_potential(footprints, irradiance)` → per-roof kWh.
- [ ] Unit tests + sanity checks for each tool. Simple DuckDB cache keyed by AOI+layer.

### Phase 2 — Solar module (first shippable, useful thing)
- [ ] Compose the Phase-1 tools: roof area × usable fraction (~0.7) × PVGIS output →
      annual kWh, + rough payback estimate.
- [ ] Draw per-building results on the map (color by potential); charts for totals.
- [ ] Add a clear UI note about assumptions (see caveats §8).
- [ ] **Milestone: solar works end-to-end for Jamshedpur.**

### Phase 3 — EO Analyst module (the resume differentiator)
- [ ] LangGraph agent (LLM: **Groq — Llama 3.3 70B Versatile**, via `langchain-groq`) that
      maps NL questions → tool calls from the *same* library (add `compute_ndvi`,
      `land_cover`, `change_detection` as validated tools).
- [ ] Three guardrails:
  - It can **only** call registered tools (no freehand code).
  - Every answer is **grounded in computed numbers**, not narrated from the LLM's head.
  - Low-confidence results route to a **"needs review"** state instead of bluffing.
- [ ] A small **evaluation set** (~12 questions with known answers) to measure accuracy and
      "correctly abstains" rate.

### Phase 4 — Prove extensibility + go public
- [ ] Add one more module (flood/hazard overlay via WRI Aqueduct or Sentinel-1) to show the
      framework pays off.
- [ ] Deploy (Streamlit Community Cloud / HF Spaces) → a real link.
- [ ] Write the README with the architecture diagram and the eval numbers.

---

## 8. Resources & references

### Building footprints
- **Google Open Buildings** — https://sites.research.google/open-buildings/ (also in the
  Earth Engine catalog as `GOOGLE/Research/open-buildings/v3/polygons`)
- Microsoft Global Building Footprints — https://github.com/microsoft/GlobalMLBuildingFootprints

### Solar radiation / PV estimation
- **PVGIS** (JRC, has an API) — https://re.jrc.ec.europa.eu/pvg_tools/en/
- **Global Solar Atlas** — https://globalsolaratlas.info/
- **NASA POWER** (solar/meteo API) — https://power.larc.nasa.gov/

### Imagery, catalog & compute
- **Google Earth Engine** — https://earthengine.google.com/  · datasets:
  https://developers.google.com/earth-engine/datasets
- **geemap** — https://geemap.org/  ·  **leafmap** — https://leafmap.org/
- **STAC spec** — https://stacspec.org/  ·  `pystac-client` —
  https://pystac-client.readthedocs.io/
- **Microsoft Planetary Computer** — https://planetarycomputer.microsoft.com/
- **Element84 Earth Search** (Sentinel/Landsat STAC) — https://earth-search.aws.element84.com/v1

### Hazard layers (for later modules)
- **WRI Aqueduct Flood Hazard** — in Earth Engine as `WRI/Aqueduct_Flood_Hazard_Maps/V2`
  ·  https://www.wri.org/aqueduct

### Framework / app libraries
- **FastAPI** — https://fastapi.tiangolo.com/
- **Streamlit** — https://streamlit.io/
- **DuckDB spatial** — https://duckdb.org/docs/stable/core_extensions/spatial/overview
- **LangGraph** — https://langchain-ai.github.io/langgraph/
- Python geo core: `geopandas` (https://geopandas.org/), `rasterio`
  (https://rasterio.readthedocs.io/), `rioxarray` (https://corteva.github.io/rioxarray/)

### Prior art & further reading (agentic Earth observation)
- *Towards LLM Agents for Earth Observation* (UnivEARTH benchmark — the "33% / 58% failure"
  finding) — arXiv **2504.12110**
- *EarthAgent / Earth-Agent* — arXiv **2509.23141**
- MCP server for Earth-Engine downloads — https://github.com/kuzhang/mcp-gee-satellite-download
- These are the systems you're improving on; skim them for tool-design patterns and to know
  what's already been tried.

---

## 9. Honest caveats (state these, don't hide them)

- **Rooftop area only.** The MVP estimates from footprint *area* × a usable fraction. Real
  yield depends on roof tilt, orientation, and shading, which need a surface model
  (LiDAR/DSM) you won't easily get for NER. Show the assumption in the UI — that reads as
  *informed*, not naive.
- **Imagery resolution.** Free Sentinel-2 (10 m) is too coarse to segment individual roofs;
  that's exactly why the MVP leans on ready-made Open Buildings footprints instead of
  training a model. Training your own segmentation model is an optional later phase to
  showcase ML — not a blocker.
- **Attribution & provenance.** Keep "which source, which date" in every result. It's cheap,
  and it's the data-governance instinct the climate/ESG geospatial roles screen for.

---

## 10. What makes this resume-strong

- A line like *"built a geospatial agent and measured its reliability, adding a validation
  layer that cut hallucinated answers from X% to Y%"* beats "used an LLM." The eval set in
  Phase 3 is what lets you write that.
- You designed the **architecture and the flow**; AI accelerated the build. The validated
  tool library, the guardrails, and the human-in-the-loop review are the parts that are
  demonstrably *yours*.

---

*Next step: scaffold the Phase-0 repo structure and write the first two validated tools
(`get_footprints` + `estimate_solar_potential`) so there's a running spine to build on.*