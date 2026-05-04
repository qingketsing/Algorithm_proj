# Delivery Route Optimizer — Design Spec

**Date:** 2026-04-28
**Status:** Approved

## Overview

Delivery route optimization with bidirectional pathfinding, solving 4 strategies on a 200-node graph, visualized with Leaflet + OpenStreetMap. Python backend (FastAPI), React frontend (Vite), Docker deployment.

## Architecture

```
docker-compose.yml
├── backend/                     # Python FastAPI
│   ├── Dockerfile
│   ├── requirements.txt
│   ├── app/
│   │   ├── main.py              # FastAPI app, CORS, mount routers
│   │   ├── routers/api.py       # POST /api/generate, GET /api/health
│   │   ├── algorithm/
│   │   │   ├── graph_generator.py         # Node/edge/order generation
│   │   │   ├── haversine.py              # Spherical distance
│   │   │   ├── bidirectional_dijkstra.py  # Core bidirectional search
│   │   │   └── route_optimizer.py        # Precompute matrix + enumerate 4 strategies
│   │   ├── models/schemas.py   # Pydantic models
│   │   └── services/route_service.py  # Orchestration layer
│   └── tests/
│
├── frontend/                   # React + Vite + TypeScript
│   ├── Dockerfile
│   ├── nginx.conf
│   ├── package.json
│   ├── vite.config.ts
│   ├── index.html
│   └── src/
│       ├── App.tsx
│       ├── App.css
│       ├── api/routeApi.ts          # Backend API calls
│       ├── types/index.ts           # TypeScript interfaces
│       ├── components/
│       │   ├── MapView.tsx           # Leaflet container
│       │   ├── NodeLayer.tsx         # Node rendering (3 types)
│       │   ├── EdgeLayer.tsx         # Road network rendering
│       │   ├── RouteLayer.tsx        # Optimal route highlight
│       │   ├── ControlPanel.tsx      # Strategy selector + results
│       │   └── LoadingBar.tsx        # Pre-computation progress
│       └── styles/
│
└── README.md
```

## Data Flow

```
React Frontend                    Python Backend
─────────                         ─────────
Page load ── POST /api/generate ──► 1. Generate graph (~5ms)
                                      2. Precompute 55× bidirectional search (~30ms)
                                      3. Enumerate 3.6M perms, 4 strategies (~200ms)
            ◄── JSON response ────    4. Return all data (~250ms total)

User switches strategy → reads from cached data → O(1) instant
Route highlight → reads full_path_coords from cached result
```

## API Design

| Method | Path | Request | Response |
|--------|------|---------|----------|
| POST | `/api/generate` | (none) | `GenerateResponse` |
| GET | `/api/health` | (none) | `{"status":"ok"}` |

### GenerateResponse Schema

```json
{
  "nodes": [{ "id": 0, "type": "restaurant", "lat": 31.2, "lng": 121.4, "name": "restaurant_0" }, ...],
  "edges": [{ "from_node": 0, "to_node": 5, "weight": 2.3, "is_bidirectional": true }, ...],
  "orders": [{ "node_id": 3, "expected_time": 25.0, "is_priority": false, "deadline": null }, ...],
  "strategies": [
    {
      "strategy": "min_completion_time",
      "completion_time": 28.5,
      "total_wait": 142.3,
      "order_sequence": [5, 12, 3, ...],
      "full_path_coords": [[31.2, 121.4], [31.21, 121.41], ...],
      "total_distance_km": 6.8,
      "each_arrival": [3.2, 5.8, 8.1, ...],
      "priority_met": null
    },
    ... // 4 strategies total
  ],
  "computation_time_ms": 246.0
}
```

## Module Design

### 1. Graph Generator (`graph_generator.py`)

**Input:** `GenerationConfig` dataclass (node_count=200, community_count=20, center coords, speed=30km/h, etc.)

**Process:**
1. Create 200 nodes: node[0]=restaurant, node[1..20]=community, node[21..199]=intersection. Random lat/lng within ~10km spread.
2. Generate edges: Kruskal MST for connectivity, then add random nearby edges until min_degree=3 per node.
3. For each edge, p=0.8 both directions (bidirectional edge as two directed edges), p=0.2 random one direction.
4. Weight = (Haversine distance in km / 30 km/h) × 60 minutes.
5. Pick 10 random communities as orders. Random expected_time ∈ [15,45]. Random one as priority with deadline = expected_time/2.
6. Fallback: if any node degree < 3 after generation, connect to nearest unconnected node.

**Output:** `GraphData(nodes, graph, rev_graph, orders, key_node_ids=[0, o1, ..., o10])`

### 2. Bidirectional Dijkstra (`bidirectional_dijkstra.py`)

**Signature:** `bidirectional_dijkstra(start, end, graph, rev_graph) -> (float, list[int])`

**Algorithm:**
- Two priority queues (forward from start, backward from end)
- Alternate expansion, pick smaller queue first each iteration
- Prune when `current_dist + min_opposite_seen >= best_dist`
- Meeting check after each node expansion (both directions)
- Reconstruct path: parent_f from start→meeting + parent_b from meeting→end
- Edge cases: start==end returns (0, [start]); unreachable returns (inf, [])

**MinHeap:** Python `heapq` wrapper with `push(node, priority)` / `pop()` / `is_empty()`.

### 3. Route Optimizer (`route_optimizer.py`)

**Precompute:** Call bidirectional_dijkstra for all 55 pairs among 11 key nodes → `shortest_time[11][11]`, `shortest_path[11][11]`.

**Enumerate:** For each of 3,628,800 permutations (10!):

| Strategy | Objective | Logic |
|----------|-----------|-------|
| 1. Min completion | `min(arrival[10])` | Pick min completion_time across all perms |
| 2. Min total wait | `min(Σ arrival[1..10])` | Pick min total_wait across all perms |
| 3. Priority first | `min(arrival[10])` subject to `arrival[p] ≤ deadline` | Filter feasible perms, take min completion_time. If none feasible, pick min `max(0, arrival[p]-deadline)`, set priority_met=false |
| 4. Balanced | `min(0.5×T/T_min + 0.5×W/W_min)` | Normalize by strategy 1 and 2 best values, minimize weighted sum |

**Performance:** ~250ms total Python — no Web Worker needed.

### 4. API Layer

- FastAPI with CORS allowed from frontend origin
- Single endpoint returns everything — no polling needed
- Pydantic validation on all inputs/outputs
- Error handling: 422 for validation, 500 for internal errors

### 5. Frontend Components

| Component | Responsibility |
|-----------|---------------|
| `App.tsx` | Top-level state: loading, data, activeStrategy. Fetches on mount. |
| `MapView.tsx` | Leaflet `MapContainer` with TileLayer (OpenStreetMap), hosts child layers |
| `NodeLayer.tsx` | Restaurant: green marker icon. Order community: red marker icon with popup. Other community: gray CircleMarker. Intersection: blue CircleMarker r=4. |
| `EdgeLayer.tsx` | All edges as Polyline — solid gray (bidirectional) / dashed gray (unidirectional), grouped in FeatureGroup |
| `RouteLayer.tsx` | Effect-based: removes old Polyline, adds new one in red (weight=4), calls fitBounds |
| `ControlPanel.tsx` | Strategy dropdown, result summary cards, order timeline table, priority status indicator |
| `LoadingBar.tsx` | Progress bar during initial API call |

### 6. Responsive Layout

- Desktop: 70/30 split (map left, panel right)
- Mobile (<768px): stacked vertically (map top, panel bottom)
- Leaflet handles touch events for mobile map interaction

## Testing Strategy

### Backend Tests

| Test | What it validates |
|------|-------------------|
| `test_graph_generator` | 200 nodes created, types correct, min_degree≥3, graph connected, 10 orders with 1 priority |
| `test_bidirectional_dijkstra` | start==end, simple linear path, one-way edge correctness, shortest path chosen, unreachable nodes, consistency with unidirectional Dijkstra on random graphs |
| `test_route_optimizer` | 4 strategies produce valid results, strategy 3 respects deadline, strategy 4 result differs from 1 and 2 |

### Frontend Verification

| Check | How |
|-------|-----|
| Map renders | Open in browser, verify tiles + nodes + edges visible |
| Strategy switch | Select each strategy, confirm red route changes |
| Panel data | Verify completion_time and total_wait update on switch |
| Priority status | For strategy 3, check green ✓ or red ✗ appears |
| Mobile layout | Resize to <768px, confirm panel stacks below map |

## Deployment

- **Development:** `docker compose up` — backend :8000, frontend :3000 (vite dev with proxy)
- **Production:** `docker compose up` — backend :8000, frontend nginx :80
- **Frontend Vercel:** `vercel --prod` from `frontend/` directory
- **Backend:** Docker-capable host (Railway, Fly.io, VPS), expose port 8000
- **CORS:** Backend reads `CORS_ORIGINS` env var, allows both local dev and production origins

## Dependencies

### Backend (pip)
- fastapi, uvicorn, pydantic (no algorithm libraries — all self-implemented)

### Frontend (npm)
- react, react-dom, react-leaflet, leaflet, @types/leaflet
- vite, @vitejs/plugin-react, typescript

### External Resources
- OpenStreetMap tile server (free, no API key)
- No external routing API (self-implemented bidirectional search)

## Verification Checklist (from spec section 9)

1. 200+ nodes with restaurant/community/intersection distinction
2. Road network with bi-directional and uni-directional edges
3. 4 strategies all compute optimal routes, highlighted on map
4. Strategy 3 priority customer delivered before deadline (or alert shown)
5. Strategy 4 result differs from strategies 1 and 2
6. Switching strategies updates route and panel instantly
7. All code self-written, no external routing API
8. Deployable to public URL
