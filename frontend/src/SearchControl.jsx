import { useEffect } from "react";
import { useMap } from "react-leaflet";
import { GeoSearchControl, OpenStreetMapProvider } from "leaflet-geosearch";
import "leaflet-geosearch/dist/geosearch.css";

// Free, no-key location search (Nominatim/OpenStreetMap) so users can jump to
// a place instead of blindly panning the map to find it.
export default function SearchControl() {
  const map = useMap();

  useEffect(() => {
    const control = new GeoSearchControl({
      // provider: new OpenStreetMapProvider(),
      provider: new OpenStreetMapProvider({
        params: {
          countrycodes: "in",
          viewbox: "68,37,97.5,6", // west,north,east,south — bounds search to India
          bounded: 1,
        },
      }),
      style: "bar",
      showMarker: true,
      showPopup: false,
      autoClose: true,
      keepResult: true,
      searchLabel: "Search for a place...",
    });
    map.addControl(control);
    return () => map.removeControl(control);
  }, [map]);

  return null;
}
