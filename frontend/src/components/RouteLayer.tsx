import { useEffect, useRef } from 'react';
import { useMap } from 'react-leaflet';
import L from 'leaflet';

interface RouteLayerProps {
  coords: [number, number][];
}

export default function RouteLayer({ coords }: RouteLayerProps) {
  const polyRef = useRef<L.Polyline | null>(null);
  const map = useMap();

  useEffect(() => {
    if (polyRef.current) {
      map.removeLayer(polyRef.current);
      polyRef.current = null;
    }
    if (coords.length === 0) return;

    polyRef.current = L.polyline(coords, {
      color: '#e53935',
      weight: 4,
      opacity: 0.9,
    }).addTo(map);

    map.fitBounds(polyRef.current.getBounds(), { padding: [30, 30] });

    return () => {
      if (polyRef.current) {
        map.removeLayer(polyRef.current);
      }
    };
  }, [coords, map]);

  return null;
}
