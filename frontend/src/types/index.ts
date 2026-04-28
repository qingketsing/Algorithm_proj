export type NodeType = 'restaurant' | 'community' | 'intersection';

export interface ApiNode {
  id: number;
  type: NodeType;
  lat: number;
  lng: number;
  name: string;
}

export interface ApiOrder {
  node_id: number;
  expected_time: number;
  is_priority: boolean;
  deadline: number | null;
}

export interface ApiEdge {
  from_node: number;
  to_node: number;
  weight: number;
  is_bidirectional: boolean;
}

export interface StrategyResult {
  strategy: string;
  completion_time: number;
  total_wait: number;
  order_sequence: number[];
  full_path_coords: [number, number][];
  total_distance_km: number;
  each_arrival: number[];
  priority_met: boolean | null;
}

export interface GenerateResponse {
  nodes: ApiNode[];
  edges: ApiEdge[];
  orders: ApiOrder[];
  strategies: StrategyResult[];
  computation_time_ms: number;
}
