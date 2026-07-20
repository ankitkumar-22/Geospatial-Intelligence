const API_BASE = import.meta.env.VITE_API_BASE || "http://localhost:8000";

async function handle(res, fallbackLabel) {
  if (!res.ok) {
    const body = await res.json().catch(() => null);
    throw new Error(body?.detail || `${fallbackLabel} failed: ${res.status}`);
  }
  return res.json();
}

export async function submitAOI(geometry) {
  const res = await fetch(`${API_BASE}/api/aoi`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ geometry }),
  });
  return handle(res, "submitAOI");
}

export async function runModule(moduleId, aoiId, buildingIds, params = {}) {
  const res = await fetch(`${API_BASE}/api/modules/${moduleId}/run`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ aoi_id: aoiId, building_ids: buildingIds, params }),
  });
  return handle(res, "runModule");
}

export async function getJob(jobId) {
  const res = await fetch(`${API_BASE}/api/jobs/${jobId}`);
  return handle(res, "getJob");
}
