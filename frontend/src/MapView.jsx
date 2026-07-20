import { MapContainer, TileLayer, LayersControl, GeoJSON } from "react-leaflet";
import "leaflet/dist/leaflet.css";
import DrawRectangle from "./DrawRectangle";
import SearchControl from "./SearchControl";
import { getColor } from "./colorScale";

const JAMSHEDPUR = [22.8046, 86.2029];

export default function MapView({
  drawMode,
  onCreated,
  footprints,
  solarResult,
  selectedIds,
  onToggleBuilding,
  maxAnnualKwh,
}) {
  return (
    <MapContainer center={JAMSHEDPUR} zoom={15} style={{ height: "100%", width: "100%" }}>
      <LayersControl position="topright">
        <LayersControl.BaseLayer checked name="Street">
          <TileLayer
            attribution='&copy; OpenStreetMap contributors'
            url="https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png"
          />
        </LayersControl.BaseLayer>
        <LayersControl.BaseLayer name="Satellite">
          <TileLayer
            attribution="Tiles &copy; Esri — Source: Esri, Maxar, Earthstar Geographics"
            url="https://server.arcgisonline.com/ArcGIS/rest/services/World_Imagery/MapServer/tile/{z}/{y}/{x}"
          />
        </LayersControl.BaseLayer>
      </LayersControl>

      <SearchControl />
      <DrawRectangle active={drawMode} onCreated={onCreated} />

      {!solarResult && footprints && footprints.features.length > 0 && (
        <GeoJSON
          key={`footprints-${footprints.features.length}-${[...selectedIds].sort().join(",")}`}
          data={footprints}
          style={(feature) => {
            const selected = selectedIds.has(feature.id);
            return {
              color: selected ? "#2b8cbe" : "#555555",
              weight: selected ? 3 : 1,
              fillColor: selected ? "#2b8cbe" : "#999999",
              fillOpacity: selected ? 0.5 : 0.2,
            };
          }}
          onEachFeature={(feature, layer) => {
            layer.on("click", () => onToggleBuilding(feature.id));
          }}
        />
      )}

      {solarResult && (
        <GeoJSON
          key={`solar-${solarResult.stats.total_annual_kwh}`}
          data={solarResult.geojson}
          style={(feature) => ({
            color: "#333333",
            weight: 1,
            fillColor: getColor(feature.properties.annual_kwh, maxAnnualKwh),
            fillOpacity: 0.75,
          })}
          onEachFeature={(feature, layer) => {
            const p = feature.properties;
            layer.bindPopup(
              `<strong>Building ${p.building_id}</strong><br/>` +
                `Area: ${p.area_in_meters.toFixed(0)} m²<br/>` +
                `System size: ${p.system_kwp} kWp<br/>` +
                `Est. annual generation: ${p.annual_kwh.toLocaleString()} kWh<br/>` +
                `Payback: ${p.payback_years ?? "n/a"} yrs<br/>` +
                `<em>Source: ${p.irradiance_source}</em>`
            );
          }}
        />
      )}
    </MapContainer>
  );
}
