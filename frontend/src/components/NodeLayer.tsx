import { Marker, Popup, CircleMarker } from 'react-leaflet';
import L from 'leaflet';
import type { ApiNode, ApiOrder } from '../types';

interface NodeLayerProps {
  nodes: ApiNode[];
  orders: ApiOrder[];
}

const restaurantIcon = L.divIcon({
  className: 'custom-marker',
  html: '<div style="background:#4CAF50;width:24px;height:24px;border-radius:50%;border:3px solid white;box-shadow:0 2px 4px rgba(0,0,0,0.3);"></div>',
  iconSize: [24, 24],
  iconAnchor: [12, 12],
});

const orderIcon = L.divIcon({
  className: 'custom-marker',
  html: '<div style="background:#F44336;width:24px;height:24px;border-radius:50%;border:3px solid white;box-shadow:0 2px 4px rgba(0,0,0,0.3);"></div>',
  iconSize: [24, 24],
  iconAnchor: [12, 12],
});

export default function NodeLayer({ nodes, orders }: NodeLayerProps) {
  const orderNodeIds = new Set(orders.map(o => o.node_id));
  const orderMap = new Map(orders.map(o => [o.node_id, o]));

  return (
    <>
      {nodes.map(node => {
        if (node.type === 'restaurant') {
          return (
            <Marker key={node.id} position={[node.lat, node.lng]} icon={restaurantIcon}>
              <Popup>餐馆 (起点)</Popup>
            </Marker>
          );
        }
        if (orderNodeIds.has(node.id)) {
          const order = orderMap.get(node.id)!;
          const orderIdx = orders.findIndex(o => o.node_id === node.id) + 1;
          return (
            <Marker key={node.id} position={[node.lat, node.lng]} icon={orderIcon}>
              <Popup>
                订单 #{orderIdx}<br />
                期望时间: {order.expected_time} 分钟
                {order.is_priority && (
                  <><br />优先订单<br />截止: {order.deadline} 分钟</>
                )}
              </Popup>
            </Marker>
          );
        }
        if (node.type === 'community') {
          return (
            <CircleMarker key={node.id}
              center={[node.lat, node.lng]}
              radius={6}
              pathOptions={{ color: '#999', fillColor: '#ccc', fillOpacity: 0.6 }} />
          );
        }
        return (
          <CircleMarker key={node.id}
            center={[node.lat, node.lng]}
            radius={4}
            pathOptions={{ color: '#2196F3', fillColor: '#64B5F6', fillOpacity: 0.5 }} />
        );
      })}
    </>
  );
}
