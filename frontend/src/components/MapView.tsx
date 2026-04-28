import { MapContainer, TileLayer } from 'react-leaflet';
import type { ApiNode, ApiEdge, ApiOrder } from '../types';
import NodeLayer from './NodeLayer';
import EdgeLayer from './EdgeLayer';
import RouteLayer from './RouteLayer';

interface MapViewProps {
  nodes: ApiNode[];
  edges: ApiEdge[];
  orders: ApiOrder[];
  routeCoords: [number, number][];
}

const CENTER: [number, number] = [31.25, 121.45];

export default function MapView({ nodes, edges, orders, routeCoords }: MapViewProps) {
  return (
    <MapContainer center={CENTER} zoom={13} className="map-container">
      <TileLayer
        url="https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png"
        attribution="&copy; OpenStreetMap contributors"
      />
      <EdgeLayer edges={edges} nodes={nodes} />
      <NodeLayer nodes={nodes} orders={orders} />
      <RouteLayer coords={routeCoords} />
    </MapContainer>
  );
}
