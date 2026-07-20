import hashlib
import json
import uuid
from typing import Any

from fastapi import BackgroundTasks, FastAPI, HTTPException, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from pydantic import BaseModel

import modules  # noqa: F401  (import triggers module registration)
from core.catalog import cache as aoi_cache
from core.tools.footprints import AOITooLargeError, get_footprints
from modules.registry import AOI, get_module, list_modules

app = FastAPI(title="Geospatial Intelligence Platform API")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173"],  # Vite dev server
    allow_methods=["*"],
    allow_headers=["*"],
)

# Phase 1 TODO: job store is still in-memory; move to DuckDB (or a real queue)
# once jobs need to survive a server restart.
_JOBS: dict[str, dict[str, Any]] = {}


@app.exception_handler(Exception)
async def unhandled_exception_handler(request: Request, exc: Exception) -> JSONResponse:
    # Starlette's default 500 handling bypasses CORSMiddleware, so an unhandled
    # exception shows up in the browser as an opaque "Failed to fetch" instead of
    # a readable error. Routing it through a normal JSONResponse keeps CORS headers intact.
    return JSONResponse(status_code=500, content={"detail": f"internal error: {exc}"})


class AOIRequest(BaseModel):
    geometry: dict[str, Any]


class ModuleRunRequest(BaseModel):
    aoi_id: str
    building_ids: list[str] | None = None
    params: dict[str, Any] = {}


@app.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok"}


@app.get("/modules")
def modules_list() -> list[dict[str, Any]]:
    return list_modules()


@app.post("/api/aoi")
def submit_aoi(req: AOIRequest) -> dict[str, Any]:
    normalized = json.dumps(req.geometry, sort_keys=True)
    aoi_id = hashlib.sha256(normalized.encode()).hexdigest()[:16]

    entry = aoi_cache.get_aoi(aoi_id)
    if entry is None:
        try:
            footprints = get_footprints(req.geometry)
        except AOITooLargeError as exc:
            raise HTTPException(status_code=400, detail=str(exc))
        provenance = {"source": "Google Open Buildings v3", "date": None}
        aoi_cache.put_aoi(aoi_id, req.geometry, footprints, provenance)
        entry = {"geometry": req.geometry, "footprints": footprints, "provenance": provenance}

    return {
        "aoi_id": aoi_id,
        "footprints": entry["footprints"],
        "provenance": entry["provenance"],
    }


def _execute_module(job_id: str, module_id: str, req: ModuleRunRequest) -> None:
    module = get_module(module_id)
    if module is None:
        _JOBS[job_id] = {"status": "error", "result": None, "error": f"unknown module {module_id}"}
        return

    aoi_entry = aoi_cache.get_aoi(req.aoi_id)
    if aoi_entry is None:
        _JOBS[job_id] = {"status": "error", "result": None, "error": f"unknown aoi_id {req.aoi_id}"}
        return

    try:
        aoi = AOI(geometry=aoi_entry["geometry"])
        params = {**req.params, "footprints": aoi_entry["footprints"], "building_ids": req.building_ids}
        result = module.run(aoi, params)
        _JOBS[job_id] = {"status": "done", "result": result.__dict__, "error": None}
    except (NotImplementedError, ValueError) as exc:
        _JOBS[job_id] = {"status": "error", "result": None, "error": str(exc)}


@app.post("/api/modules/{module_id}/run")
def run_module(module_id: str, req: ModuleRunRequest, background_tasks: BackgroundTasks) -> dict[str, str]:
    if get_module(module_id) is None:
        raise HTTPException(status_code=404, detail=f"unknown module {module_id}")

    job_id = str(uuid.uuid4())
    _JOBS[job_id] = {"status": "pending", "result": None, "error": None}
    background_tasks.add_task(_execute_module, job_id, module_id, req)
    return {"job_id": job_id}


@app.get("/api/jobs/{job_id}")
def job_status(job_id: str) -> dict[str, Any]:
    job = _JOBS.get(job_id)
    if job is None:
        raise HTTPException(status_code=404, detail="unknown job_id")
    return job
