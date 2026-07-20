const STATUS_MESSAGES = {
  idle: 'Search for a place, or click "Draw AOI" and drag a rectangle on the map.',
  "fetching-footprints": "Fetching building footprints for the selected area...",
  "no-buildings": "No buildings found in this area — try a different location.",
  "footprints-ready":
    "Buildings loaded. Click roofs to select specific ones, or estimate for all.",
  "running-solar": "Estimating solar potential...",
  "solar-ready": "Done — results below.",
};

function StatCard({ label, value }) {
  return (
    <div className="stat-card">
      <div className="stat-value">{value}</div>
      <div className="stat-label">{label}</div>
    </div>
  );
}

export default function ResultsPanel({ status, loading, error, footprints, selectedIds, solarResult }) {
  return (
    <aside className="sidebar">
      <p className="status-line">
        {loading && <span className="spinner" aria-hidden="true" />}
        {STATUS_MESSAGES[status] ?? status}
      </p>

      {error && <p className="error-line">Error: {error}</p>}

      {footprints && !solarResult && (
        <p className="muted">
          {footprints.features.length} building{footprints.features.length === 1 ? "" : "s"} found
          {selectedIds.size > 0 ? `, ${selectedIds.size} selected` : ""}.
        </p>
      )}

      {solarResult && (
        <>
          <div className="stats-grid">
            <StatCard label="Buildings" value={solarResult.stats.building_count} />
            <StatCard
              label="Total system size"
              value={`${solarResult.stats.total_system_kwp.toLocaleString()} kWp`}
            />
            <StatCard
              label="Est. annual generation"
              value={`${solarResult.stats.total_annual_kwh.toLocaleString()} kWh`}
            />
          </div>

          <p className="provenance">
            Footprints: {solarResult.provenance.footprints_source} · Irradiance:{" "}
            {solarResult.provenance.irradiance_sources.join(", ")}
          </p>

          <p className="caveat">
            Assumes {Math.round(solarResult.stats.coverage_fraction * 100)}% usable roof area and
            standard panel density. Real yield depends on roof tilt, orientation and shading,
            which aren't modeled in this MVP.
          </p>

          <table className="building-table">
            <thead>
              <tr>
                <th>#</th>
                <th>Area (m²)</th>
                <th>System (kWp)</th>
                <th>Annual (kWh)</th>
                <th>Payback (yrs)</th>
              </tr>
            </thead>
            <tbody>
              {[...solarResult.geojson.features]
                .sort((a, b) => b.properties.annual_kwh - a.properties.annual_kwh)
                .map((f) => (
                  <tr key={f.id}>
                    <td>{f.properties.building_id}</td>
                    <td>{f.properties.area_in_meters.toFixed(0)}</td>
                    <td>{f.properties.system_kwp}</td>
                    <td>{f.properties.annual_kwh.toLocaleString()}</td>
                    <td>{f.properties.payback_years ?? "—"}</td>
                  </tr>
                ))}
            </tbody>
          </table>
        </>
      )}
    </aside>
  );
}
