import { Polyline, FeatureGroup } from 'react-leaflet';
import type { ApiEdge, ApiNode } from '../types';

interface EdgeLayerProps {
  edges: ApiEdge[];
  nodes: ApiNode[];
}

export default function EdgeLayer({ edges, nodes }: EdgeLayerProps) {
  const nodeMap = new Map(nodes.map(n => [n.id, n]));

  return (
    <FeatureGroup>
      {edges.map((edge, idx) => {
        const from = nodeMap.get(edge.from_node);
        const to = nodeMap.get(edge.to_node);
        if (!from || !to) return null;
        return (
          <Polyline
            key={idx}
            positions={[[from.lat, from.lng], [to.lat, to.lng]]}
            pathOptions={{
              color: '#888',
              weight: 1.5,
              opacity: 0.3,
              dashArray: edge.is_bidirectional ? undefined : '5 5',
            }}
          />
        );
      })}
    </FeatureGroup>
  );
}
