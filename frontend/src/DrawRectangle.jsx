import { useEffect, useRef, useState } from "react";
import { Rectangle, useMapEvents } from "react-leaflet";

// Minimal click-drag rectangle draw tool (native react-leaflet, no leaflet-draw
// dependency — that package's ESM export is broken under Vite/Rolldown as of
// leaflet-draw 1.0.4 + react-leaflet 5).
//
// Only hijacks mouse events while `active` (draw mode) — otherwise the map
// behaves like a normal pannable/zoomable Leaflet map.
export default function DrawRectangle({ active, onCreated }) {
  const [bounds, setBounds] = useState(null);
  const startRef = useRef(null);
  const drawingRef = useRef(false);

  const map = useMapEvents({
    mousedown(e) {
      if (!active) return;
      drawingRef.current = true;
      startRef.current = e.latlng;
      setBounds([e.latlng, e.latlng]);
      map.dragging.disable();
    },
    mousemove(e) {
      if (!active || !drawingRef.current) return;
      setBounds([startRef.current, e.latlng]);
    },
    mouseup(e) {
      if (!active || !drawingRef.current) return;
      drawingRef.current = false;
      map.dragging.enable();
      const finalBounds = [startRef.current, e.latlng];

      const [a, b] = finalBounds;
      const minLat = Math.min(a.lat, b.lat);
      const maxLat = Math.max(a.lat, b.lat);
      const minLng = Math.min(a.lng, b.lng);
      const maxLng = Math.max(a.lng, b.lng);
      if (minLat === maxLat || minLng === maxLng) return; // zero-area click, ignore

      setBounds(finalBounds);
      const geometry = {
        type: "Polygon",
        coordinates: [
          [
            [minLng, minLat],
            [maxLng, minLat],
            [maxLng, maxLat],
            [minLng, maxLat],
            [minLng, minLat],
          ],
        ],
      };
      onCreated(geometry);
    },
  });

  useEffect(() => {
    map.getContainer().style.cursor = active ? "crosshair" : "";
    if (active) setBounds(null);
  }, [active, map]);

  // Safety net: if the map's container gets resized by layout changes
  // elsewhere (sidebar content changing height, window resize), Leaflet's
  // cached size can get stale and tiles render skewed until this runs.
  useEffect(() => {
    const invalidate = () => map.invalidateSize();
    const observer = new ResizeObserver(invalidate);
    observer.observe(map.getContainer());
    window.addEventListener("resize", invalidate);
    return () => {
      observer.disconnect();
      window.removeEventListener("resize", invalidate);
    };
  }, [map]);

  return bounds ? <Rectangle bounds={bounds} pathOptions={{ color: "#2b8cbe", weight: 2 }} /> : null;
}
