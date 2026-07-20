import { useState } from "react";
import MapView from "./MapView";
import ResultsPanel from "./ResultsPanel";
import { submitAOI, runModule, getJob } from "./api";
import "./App.css";

function App() {
  const [aoiId, setAoiId] = useState(null);
  const [footprints, setFootprints] = useState(null);
  const [selectedIds, setSelectedIds] = useState(new Set());
  const [solarResult, setSolarResult] = useState(null);
  const [coveragePct, setCoveragePct] = useState(70);
  const [drawMode, setDrawMode] = useState(false);
  const [status, setStatus] = useState("idle");
  const [error, setError] = useState(null);
  const [loading, setLoading] = useState(false);

  async function handleCreated(geometry) {
    setDrawMode(false);
    setSolarResult(null);
    setSelectedIds(new Set());
    setError(null);
    setLoading(true);
    setStatus("fetching-footprints");
    try {
      const res = await submitAOI(geometry);
      setAoiId(res.aoi_id);
      setFootprints(res.footprints);
      setStatus(res.footprints.features.length > 0 ? "footprints-ready" : "no-buildings");
    } catch (err) {
      setError(err.message);
      setStatus("idle");
    } finally {
      setLoading(false);
    }
  }

  function handleToggleBuilding(id) {
    setSelectedIds((prev) => {
      const next = new Set(prev);
      if (next.has(id)) next.delete(id);
      else next.add(id);
      return next;
    });
  }

  async function handleRunSolar() {
    if (!aoiId) return;
    setLoading(true);
    setStatus("running-solar");
    setError(null);
    try {
      const buildingIds = selectedIds.size > 0 ? Array.from(selectedIds) : null;
      const { job_id } = await runModule("solar", aoiId, buildingIds, {
        coverage_fraction: coveragePct / 100,
      });
      let job = await getJob(job_id);
      while (job.status === "pending") {
        await new Promise((r) => setTimeout(r, 1000));
        job = await getJob(job_id);
      }
      if (job.status === "done") {
        setSolarResult(job.result);
        setStatus("solar-ready");
      } else {
        setError(job.error);
        setStatus("footprints-ready");
      }
    } catch (err) {
      setError(err.message);
    } finally {
      setLoading(false);
    }
  }

  function handleBackToSelection() {
    setSolarResult(null);
    setStatus("footprints-ready");
  }

  const maxAnnualKwh = solarResult
    ? Math.max(...solarResult.geojson.features.map((f) => f.properties.annual_kwh))
    : 0;

  return (
    <div className="app">
      <header className="app-header">
        <h1>Geospatial Intelligence Platform</h1>
        <button
          className={drawMode ? "draw-btn active" : "draw-btn"}
          onClick={() => setDrawMode((v) => !v)}
        >
          {drawMode ? "Cancel Draw" : "Draw AOI"}
        </button>
        {aoiId && !solarResult && (
          <>
            <label className="coverage-control">
              Roof coverage: {coveragePct}%
              <input
                type="range"
                min="10"
                max="100"
                step="5"
                value={coveragePct}
                onChange={(e) => setCoveragePct(Number(e.target.value))}
              />
            </label>
            <button onClick={handleRunSolar} disabled={loading || !footprints?.features.length}>
              {selectedIds.size > 0
                ? `Estimate Solar for ${selectedIds.size} Selected`
                : "Estimate Solar for All Buildings"}
            </button>
          </>
        )}
        {solarResult && <button onClick={handleBackToSelection}>Back to Selection</button>}
      </header>
      <div className="app-body">
        <div className="map-pane">
          <MapView
            drawMode={drawMode}
            onCreated={handleCreated}
            footprints={footprints}
            solarResult={solarResult}
            selectedIds={selectedIds}
            onToggleBuilding={handleToggleBuilding}
            maxAnnualKwh={maxAnnualKwh}
          />
        </div>
        <ResultsPanel
          status={status}
          loading={loading}
          error={error}
          footprints={footprints}
          selectedIds={selectedIds}
          solarResult={solarResult}
        />
      </div>
    </div>
  );
}

export default App;
