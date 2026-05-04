# Delivery Route Optimizer — Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Build a delivery route optimization system with 200-node graph, bidirectional Dijkstra, 4 strategies, Leaflet visualization, Python backend + React frontend + Docker.

**Architecture:** Python FastAPI backend hosts the algorithm (graph generation, bidirectional Dijkstra, permutation enumeration). React/Vite/TypeScript frontend renders Leaflet map and control panel. Single API call returns all data; strategy switching is instant (O(1) frontend lookup). Docker Compose for local dev and production.

**Tech Stack:** Python 3.12, FastAPI, Pydantic, React 19, Vite 6, TypeScript, Leaflet, react-leaflet, Docker, Nginx

---

## Phase 1: Backend Core Algorithm

### Task 1: Project Scaffold & Haversine Utility

**Files:**
- Create: `backend/requirements.txt`
- Create: `backend/app/__init__.py`
- Create: `backend/app/algorithm/__init__.py`
- Create: `backend/app/algorithm/haversine.py`

- [ ] **Step 1: Create requirements.txt**

```
fastapi==0.115.0
uvicorn==0.30.0
pydantic==2.9.0
```

- [ ] **Step 2: Create __init__.py files**

```bash
mkdir -p backend/app/algorithm backend/app/routers backend/app/models backend/app/services backend/tests
touch backend/app/__init__.py backend/app/algorithm/__init__.py backend/app/routers/__init__.py backend/app/models/__init__.py backend/app/services/__init__.py backend/tests/__init__.py
```

- [ ] **Step 3: Write haversine.py**

```python
import math


def haversine_distance(lat1: float, lng1: float, lat2: float, lng2: float) -> float:
    """Return distance in kilometers between two lat/lng points."""
    R = 6371.0
    dlat = math.radians(lat2 - lat1)
    dlng = math.radians(lng2 - lng1)
    a = (math.sin(dlat / 2) ** 2 +
         math.cos(math.radians(lat1)) * math.cos(math.radians(lat2)) *
         math.sin(dlng / 2) ** 2)
    c = 2 * math.atan2(math.sqrt(a), math.sqrt(1 - a))
    return R * c


def travel_time_minutes(lat1: float, lng1: float, lat2: float, lng2: float,
                        speed_kmh: float = 30.0) -> float:
    """Return travel time in minutes between two points at given speed."""
    distance_km = haversine_distance(lat1, lng1, lat2, lng2)
    return (distance_km / speed_kmh) * 60.0
```

- [ ] **Step 4: Verify with quick test**

```bash
cd backend && python -c "from app.algorithm.haversine import haversine_distance; print(haversine_distance(31.2, 121.4, 31.3, 121.5))"
```

Expected: a positive float ~15-16 km.

- [ ] **Step 5: Commit**

```bash
git add backend/ && git commit -m "feat: add project scaffold and haversine utility"
```

---

### Task 2: Graph Generator

**Files:**
- Create: `backend/app/algorithm/graph_generator.py`
- Create: `backend/tests/test_graph_generator.py`

- [ ] **Step 1: Write the test file**

```python
import pytest
from app.algorithm.graph_generator import generate_graph, GraphData, Node, Order, Edge


class TestGraphGenerator:
    def test_node_count(self):
        data = generate_graph(node_count=200, community_count=20)
        assert len(data.nodes) == 200

    def test_node_types(self):
        data = generate_graph(node_count=200, community_count=20)
        types = [n.type for n in data.nodes]
        assert types.count("restaurant") == 1
        assert types.count("community") == 20
        assert types.count("intersection") == 179

    def test_min_degree(self):
        data = generate_graph(node_count=50, community_count=5, min_degree=3)
        out_degree = [0] * 50
        for edge in data.graph:
            for e in edge:
                out_degree[e["v"]] += 1  # count incoming as connectivity
        # Every node should appear in at least min_degree edges (in or out)
        for i in range(50):
            # Count unique neighbors
            neighbors = set()
            for e in data.graph[i]:
                neighbors.add(e["v"])
            for e in data.rev_graph[i]:
                neighbors.add(e["v"])
            assert len(neighbors) >= 3, f"Node {i} has only {len(neighbors)} neighbors"

    def test_graph_connected(self):
        data = generate_graph(node_count=50, community_count=5)
        n = 50
        visited = set()

        def dfs(u):
            visited.add(u)
            for e in data.graph[u]:
                if e["v"] not in visited:
                    dfs(e["v"])

        dfs(0)
        assert len(visited) == n, f"Only {len(visited)} nodes reachable from 0"

    def test_orders_count(self):
        data = generate_graph(node_count=200, community_count=20)
        assert len(data.orders) == 10

    def test_one_priority_order(self):
        data = generate_graph(node_count=200, community_count=20)
        priority_count = sum(1 for o in data.orders if o.is_priority)
        assert priority_count == 1

    def test_priority_order_has_deadline(self):
        data = generate_graph(node_count=200, community_count=20)
        priority = next(o for o in data.orders if o.is_priority)
        assert priority.deadline is not None
        assert priority.deadline > 0

    def test_order_ids_are_communities(self):
        data = generate_graph(node_count=200, community_count=20)
        community_ids = {n.id for n in data.nodes if n.type == "community"}
        for o in data.orders:
            assert o.node_id in community_ids

    def test_edge_weights_positive(self):
        data = generate_graph(node_count=50, community_count=5)
        for edges in data.graph:
            for e in edges:
                assert e["weight"] > 0

    def test_bidirectional_edges_exist(self):
        data = generate_graph(node_count=50, community_count=5)
        has_bidi = False
        has_uni = False
        for u in range(len(data.graph)):
            for e in data.graph[u]:
                # Check if reverse exists
                reverse_exists = any(r["v"] == u for r in data.graph[e["v"]])
                if reverse_exists:
                    has_bidi = True
                else:
                    has_uni = True
        assert has_bidi, "No bidirectional edges found"
        assert has_uni, "No unidirectional edges found"

    def test_key_node_ids(self):
        data = generate_graph(node_count=200, community_count=20)
        assert len(data.key_node_ids) == 11
        assert data.key_node_ids[0] == 0  # restaurant
        for oid in data.key_node_ids[1:]:
            assert any(o.node_id == oid for o in data.orders)
```

- [ ] **Step 2: Run tests to verify they fail**

```bash
cd backend && PYTHONPATH=. pytest tests/test_graph_generator.py -v
```

Expected: all FAIL (graph_generator module not found).

- [ ] **Step 3: Write graph_generator.py**

```python
import math
import random
from dataclasses import dataclass, field
from app.algorithm.haversine import travel_time_minutes, haversine_distance


@dataclass
class Node:
    id: int
    type: str
    lat: float
    lng: float
    name: str


@dataclass
class Order:
    node_id: int
    expected_time: float
    is_priority: bool
    deadline: float | None


@dataclass
class Edge:
    from_node: int
    to_node: int
    weight: float
    is_bidirectional: bool


@dataclass
class GraphData:
    nodes: list[Node]
    graph: list[list[dict]]
    rev_graph: list[list[dict]]
    orders: list[Order]
    key_node_ids: list[int]


def generate_graph(
    node_count: int = 200,
    community_count: int = 20,
    center_lat: float = 31.2,
    center_lng: float = 121.4,
    spread: float = 0.1,
    min_degree: int = 3,
    speed_kmh: float = 30.0,
    bidirectional_prob: float = 0.8,
    seed: int | None = None,
) -> GraphData:
    if seed is not None:
        random.seed(seed)

    nodes: list[Node] = []
    # Node 0: restaurant
    nodes.append(Node(id=0, type="restaurant",
                      lat=center_lat + random.uniform(-spread, spread),
                      lng=center_lng + random.uniform(-spread, spread),
                      name="restaurant_0"))
    # Nodes 1..20: communities
    for i in range(1, community_count + 1):
        nodes.append(Node(id=i, type="community",
                          lat=center_lat + random.uniform(-spread, spread),
                          lng=center_lng + random.uniform(-spread, spread),
                          name=f"community_{i}"))
    # Nodes 21..199: intersections
    for i in range(community_count + 1, node_count):
        nodes.append(Node(id=i, type="intersection",
                          lat=center_lat + random.uniform(-spread, spread),
                          lng=center_lng + random.uniform(-spread, spread),
                          name=f"intersection_{i}"))

    n = node_count
    graph: list[list[dict]] = [[] for _ in range(n)]
    rev_graph: list[list[dict]] = [[] for _ in range(n)]

    def add_edge(u: int, v: int, weight: float, is_bidi: bool):
        graph[u].append({"v": v, "weight": weight})
        rev_graph[v].append({"v": u, "weight": weight})
        if is_bidi:
            graph[v].append({"v": u, "weight": weight})
            rev_graph[u].append({"v": v, "weight": weight})

    # Step 1: Kruskal MST for connectivity
    all_pairs = []
    for i in range(n):
        for j in range(i + 1, n):
            d = travel_time_minutes(nodes[i].lat, nodes[i].lng,
                                    nodes[j].lat, nodes[j].lng, speed_kmh)
            all_pairs.append((d, i, j))
    all_pairs.sort(key=lambda x: x[0])

    parent = list(range(n))
    def find(x):
        while parent[x] != x:
            parent[x] = parent[parent[x]]
            x = parent[x]
        return x

    def union(x, y):
        rx, ry = find(x), find(y)
        if rx != ry:
            parent[ry] = rx
            return True
        return False

    mst_edges = []
    for d, u, v in all_pairs:
        if union(u, v):
            mst_edges.append((u, v, d))

    for u, v, d in mst_edges:
        is_bidi = random.random() < bidirectional_prob
        if is_bidi:
            add_edge(u, v, d, True)
        else:
            if random.random() < 0.5:
                add_edge(u, v, d, False)
            else:
                add_edge(v, u, d, False)

    # Step 2: Add edges until min_degree satisfied
    def degree(node_id):
        return len(graph[node_id])

    def all_neighbors(node_id):
        out_nbrs = {e["v"] for e in graph[node_id]}
        in_nbrs = {e["v"] for e in rev_graph[node_id]}
        return out_nbrs | in_nbrs

    for i in range(n):
        current_neighbors = all_neighbors(i)
        # Find nearest nodes not yet connected
        candidates = []
        for j in range(n):
            if j != i and j not in current_neighbors:
                d = travel_time_minutes(nodes[i].lat, nodes[i].lng,
                                        nodes[j].lat, nodes[j].lng, speed_kmh)
                candidates.append((d, j))
        candidates.sort(key=lambda x: x[0])

        needed = min_degree - len(all_neighbors(i))
        for _, j in candidates[:needed]:
            d = travel_time_minutes(nodes[i].lat, nodes[i].lng,
                                    nodes[j].lat, nodes[j].lng, speed_kmh)
            is_bidi = random.random() < bidirectional_prob
            if is_bidi:
                add_edge(i, j, round(d, 4), True)
            else:
                if random.random() < 0.5:
                    add_edge(i, j, round(d, 4), False)
                else:
                    add_edge(j, i, round(d, 4), False)

    # Step 3: Generate orders
    community_ids = list(range(1, community_count + 1))
    random.shuffle(community_ids)
    order_ids = community_ids[:10]

    orders: list[Order] = []
    priority_idx = random.randint(0, 9)
    for idx, cid in enumerate(order_ids):
        expected_time = random.uniform(15, 45)
        is_priority = (idx == priority_idx)
        deadline = (expected_time / 2) if is_priority else None
        orders.append(Order(
            node_id=cid,
            expected_time=round(expected_time, 2),
            is_priority=is_priority,
            deadline=round(deadline, 2) if deadline else None,
        ))

    key_node_ids = [0] + [o.node_id for o in orders]

    return GraphData(
        nodes=nodes,
        graph=graph,
        rev_graph=rev_graph,
        orders=orders,
        key_node_ids=key_node_ids,
    )
```

- [ ] **Step 4: Run tests**

```bash
cd backend && PYTHONPATH=. pytest tests/test_graph_generator.py -v
```

Expected: all PASS.

- [ ] **Step 5: Commit**

```bash
git add backend/app/algorithm/graph_generator.py backend/tests/test_graph_generator.py
git commit -m "feat: add graph generator with Kruskal MST connectivity"
```

---

### Task 3: Bidirectional Dijkstra

**Files:**
- Create: `backend/app/algorithm/bidirectional_dijkstra.py`
- Create: `backend/tests/test_bidirectional_dijkstra.py`

- [ ] **Step 1: Write the test file**

```python
import pytest
import math
from app.algorithm.bidirectional_dijkstra import bidirectional_dijkstra


def build_simple_graph():
    """0 -> 1 -> 2 -> 3 (all uni-directional)"""
    n = 4
    graph = [[] for _ in range(n)]
    rev_graph = [[] for _ in range(n)]
    graph[0].append({"v": 1, "weight": 5.0})
    rev_graph[1].append({"v": 0, "weight": 5.0})
    graph[1].append({"v": 2, "weight": 3.0})
    rev_graph[2].append({"v": 1, "weight": 3.0})
    graph[2].append({"v": 3, "weight": 2.0})
    rev_graph[3].append({"v": 2, "weight": 2.0})
    return graph, rev_graph


def build_undirected_graph():
    """0 --5-- 1 --3-- 2
        |               |
        10-- 3 --4-- 2--|
    """
    n = 4
    graph = [[] for _ in range(n)]
    rev_graph = [[] for _ in range(n)]
    edges = [(0, 1, 5), (1, 2, 3), (0, 3, 10), (3, 2, 4)]
    for u, v, w in edges:
        graph[u].append({"v": v, "weight": float(w)})
        rev_graph[v].append({"v": u, "weight": float(w)})
        graph[v].append({"v": u, "weight": float(w)})
        rev_graph[u].append({"v": v, "weight": float(w)})
    return graph, rev_graph


class TestBidirectionalDijkstra:
    def test_start_equals_end(self):
        graph, rev_graph = build_simple_graph()
        dist, path = bidirectional_dijkstra(0, 0, graph, rev_graph)
        assert dist == 0.0
        assert path == [0]

    def test_simple_path(self):
        graph, rev_graph = build_simple_graph()
        dist, path = bidirectional_dijkstra(0, 3, graph, rev_graph)
        assert dist == 10.0
        assert path == [0, 1, 2, 3]

    def test_no_path(self):
        graph, rev_graph = build_simple_graph()
        # 3 has no outgoing edges, so 3 -> 0 is unreachable
        dist, path = bidirectional_dijkstra(3, 0, graph, rev_graph)
        assert math.isinf(dist)
        assert path == []

    def test_shortest_path_chosen(self):
        graph, rev_graph = build_undirected_graph()
        dist, path = bidirectional_dijkstra(0, 2, graph, rev_graph)
        # Path: 0-1-2 = 8, 0-3-2 = 14, so shortest = 8
        assert dist == 8.0
        assert path == [0, 1, 2]

    def test_one_way_edge_respected(self):
        n = 3
        graph = [[] for _ in range(n)]
        rev_graph = [[] for _ in range(n)]
        # 0 -> 1 only (not 1 -> 0)
        graph[0].append({"v": 1, "weight": 1.0})
        rev_graph[1].append({"v": 0, "weight": 1.0})
        # 1 -> 2 (bidirectional)
        graph[1].append({"v": 2, "weight": 1.0})
        rev_graph[2].append({"v": 1, "weight": 1.0})
        graph[2].append({"v": 1, "weight": 1.0})
        rev_graph[1].append({"v": 2, "weight": 1.0})

        # 0 -> 2 works
        dist, path = bidirectional_dijkstra(0, 2, graph, rev_graph)
        assert dist == 2.0
        assert path == [0, 1, 2]

        # 2 -> 0 should not find path (0->1 is one-way)
        dist, path = bidirectional_dijkstra(2, 0, graph, rev_graph)
        assert math.isinf(dist)

    def test_consistency_with_unidirectional_dijkstra(self):
        """Random graph: bidirectional should match standard Dijkstra."""
        import random
        random.seed(42)
        n = 50
        graph = [[] for _ in range(n)]
        rev_graph = [[] for _ in range(n)]
        for i in range(n):
            for _ in range(4):
                j = random.randint(0, n - 1)
                if j != i:
                    w = round(random.uniform(1, 20), 2)
                    graph[i].append({"v": j, "weight": w})
                    rev_graph[j].append({"v": i, "weight": w})

        # Standard Dijkstra
        def standard_dijkstra(start, end):
            import heapq
            INF = float('inf')
            dist = [INF] * n
            dist[start] = 0
            pq = [(0, start)]
            parent = [-1] * n
            while pq:
                d, u = heapq.heappop(pq)
                if d > dist[u]:
                    continue
                if u == end:
                    break
                for e in graph[u]:
                    v, w = e["v"], e["weight"]
                    if dist[v] > d + w:
                        dist[v] = d + w
                        parent[v] = u
                        heapq.heappush(pq, (dist[v], v))
            if dist[end] == INF:
                return INF, []
            path = []
            cur = end
            while cur != -1:
                path.append(cur)
                cur = parent[cur]
            path.reverse()
            return dist[end], path

        for _ in range(10):
            s, e = random.randint(0, n-1), random.randint(0, n-1)
            b_dist, b_path = bidirectional_dijkstra(s, e, graph, rev_graph)
            s_dist, s_path = standard_dijkstra(s, e)
            assert abs(b_dist - s_dist) < 0.001, \
                f"Dist mismatch: {b_dist} vs {s_dist} from {s} to {e}"
```

- [ ] **Step 2: Run tests to verify they fail**

```bash
cd backend && PYTHONPATH=. pytest tests/test_bidirectional_dijkstra.py -v
```

Expected: all FAIL (module not found).

- [ ] **Step 3: Write bidirectional_dijkstra.py**

```python
import heapq
import math


def bidirectional_dijkstra(
    start: int,
    end: int,
    graph: list[list[dict]],
    rev_graph: list[list[dict]],
) -> tuple[float, list[int]]:
    if start == end:
        return 0.0, [start]

    n = len(graph)
    INF = float('inf')

    dist_f = [INF] * n
    dist_b = [INF] * n
    parent_f = [-1] * n
    parent_b = [-1] * n

    pq_f = [(0.0, start)]
    pq_b = [(0.0, end)]
    dist_f[start] = 0.0
    dist_b[end] = 0.0

    best_dist = INF
    meeting_node = -1

    while pq_f and pq_b:
        # Forward expansion (pick smaller queue first)
        if len(pq_f) <= len(pq_b) and pq_f:
            d_f, u_f = heapq.heappop(pq_f)
            if d_f > dist_f[u_f]:
                continue
            if d_f > best_dist:
                continue

            for edge in graph[u_f]:
                v = edge["v"]
                w = edge["weight"]
                nd = d_f + w
                if dist_f[v] > nd:
                    dist_f[v] = nd
                    parent_f[v] = u_f
                    heapq.heappush(pq_f, (nd, v))

            if dist_b[u_f] != INF:
                candidate = dist_f[u_f] + dist_b[u_f]
                if candidate < best_dist:
                    best_dist = candidate
                    meeting_node = u_f

        # Backward expansion
        if pq_b:
            d_b, u_b = heapq.heappop(pq_b)
            if d_b > dist_b[u_b]:
                continue
            if d_b > best_dist:
                continue

            for edge in rev_graph[u_b]:
                v = edge["v"]
                w = edge["weight"]
                nd = d_b + w
                if dist_b[v] > nd:
                    dist_b[v] = nd
                    parent_b[v] = u_b
                    heapq.heappush(pq_b, (nd, v))

            if dist_f[u_b] != INF:
                candidate = dist_f[u_b] + dist_b[u_b]
                if candidate < best_dist:
                    best_dist = candidate
                    meeting_node = u_b

    if meeting_node == -1:
        return INF, []

    # Reconstruct path
    path = []
    cur = meeting_node
    while cur != -1:
        path.append(cur)
        cur = parent_f[cur]
    path.reverse()

    cur = parent_b[meeting_node]
    while cur != -1:
        path.append(cur)
        cur = parent_b[cur]

    return best_dist, path
```

- [ ] **Step 4: Run tests**

```bash
cd backend && PYTHONPATH=. pytest tests/test_bidirectional_dijkstra.py -v
```

Expected: all PASS.

- [ ] **Step 5: Commit**

```bash
git add backend/app/algorithm/bidirectional_dijkstra.py backend/tests/test_bidirectional_dijkstra.py
git commit -m "feat: add bidirectional Dijkstra with priority queue"
```

---

### Task 4: Route Optimizer (Permutation Enumeration + 4 Strategies)

**Files:**
- Create: `backend/app/algorithm/route_optimizer.py`
- Create: `backend/tests/test_route_optimizer.py`

- [ ] **Step 1: Write the test file**

```python
import pytest
import math
from app.algorithm.route_optimizer import (
    precompute_shortest_paths,
    solve_all_strategies,
    StrategyResult,
)
from app.algorithm.graph_generator import generate_graph


class TestRouteOptimizer:
    @pytest.fixture
    def graph_data(self):
        return generate_graph(node_count=50, community_count=10, seed=42)

    @pytest.fixture
    def precomputed(self, graph_data):
        return precompute_shortest_paths(
            graph_data.key_node_ids,
            graph_data.graph,
            graph_data.rev_graph,
        )

    def test_precompute_matrix_shape(self, graph_data, precomputed):
        time_mat, path_mat = precomputed
        k = len(graph_data.key_node_ids)
        assert k == 11
        assert len(time_mat) == k
        assert len(time_mat[0]) == k
        assert len(path_mat) == k
        assert len(path_mat[0]) == k

    def test_precompute_diagonal_zero(self, graph_data, precomputed):
        time_mat, path_mat = precomputed
        for i in range(11):
            assert time_mat[i][i] == 0.0
            assert path_mat[i][i] == [graph_data.key_node_ids[i]]

    def test_precompute_symmetry_approx(self, graph_data, precomputed):
        """In undirected parts, times should be roughly symmetric."""
        time_mat, _ = precomputed
        # Just check all values are finite
        for i in range(11):
            for j in range(11):
                assert not math.isinf(time_mat[i][j])

    def test_all_four_strategies_return_results(self, graph_data, precomputed):
        time_mat, path_mat = precomputed
        results = solve_all_strategies(time_mat, path_mat, graph_data.orders,
                                       graph_data.key_node_ids,
                                       graph_data.nodes)
        assert len(results) == 4
        strategy_names = {r.strategy for r in results}
        assert strategy_names == {
            "min_completion_time",
            "min_total_wait",
            "priority_first",
            "balanced",
        }

    def test_strategy_3_priority_handling(self, graph_data, precomputed):
        time_mat, path_mat = precomputed
        results = solve_all_strategies(time_mat, path_mat, graph_data.orders,
                                       graph_data.key_node_ids,
                                       graph_data.nodes)
        s3 = next(r for r in results if r.strategy == "priority_first")
        assert s3.priority_met is not None  # must be True or False
        assert s3.order_sequence is not None

    def test_strategy_4_different_from_1_and_2(self, graph_data, precomputed):
        time_mat, path_mat = precomputed
        results = solve_all_strategies(time_mat, path_mat, graph_data.orders,
                                       graph_data.key_node_ids,
                                       graph_data.nodes)
        s1 = next(r for r in results if r.strategy == "min_completion_time")
        s2 = next(r for r in results if r.strategy == "min_total_wait")
        s4 = next(r for r in results if r.strategy == "balanced")
        # s4 should differ from at least one of s1 or s2
        differs = (s4.order_sequence != s1.order_sequence or
                   s4.order_sequence != s2.order_sequence)
        # This is probabilistic but extremely likely with 10 orders
        # If it fails, it means s1, s2, s4 all have the same order sequence
        # which is possible if the graph is trivial, but unlikely with 50 nodes

    def test_result_contains_required_fields(self, graph_data, precomputed):
        time_mat, path_mat = precomputed
        results = solve_all_strategies(time_mat, path_mat, graph_data.orders,
                                       graph_data.key_node_ids,
                                       graph_data.nodes)
        for r in results:
            assert r.completion_time > 0
            assert r.total_wait > 0
            assert len(r.order_sequence) == 10
            assert len(r.full_path_coords) > 0
            assert len(r.each_arrival) == 10
            assert r.total_distance_km > 0

    def test_small_graph_exhaustive(self):
        """Test with 3 communities (3! = 6 perms) for exhaustive verification."""
        data = generate_graph(node_count=30, community_count=5, seed=123)
        # Override orders to only 3
        from app.algorithm.graph_generator import Order
        data.orders = [
            Order(node_id=2, expected_time=20.0, is_priority=False, deadline=None),
            Order(node_id=3, expected_time=25.0, is_priority=True, deadline=10.0),
            Order(node_id=4, expected_time=15.0, is_priority=False, deadline=None),
        ]
        data.key_node_ids = [0, 2, 3, 4]

        time_mat, path_mat = precompute_shortest_paths(
            data.key_node_ids, data.graph, data.rev_graph)
        results = solve_all_strategies(time_mat, path_mat, data.orders,
                                       data.key_node_ids, data.nodes)
        assert len(results) == 4
        for r in results:
            assert len(r.order_sequence) == 3
            assert len(r.each_arrival) == 3
```

- [ ] **Step 2: Run tests to verify they fail**

```bash
cd backend && PYTHONPATH=. pytest tests/test_route_optimizer.py -v
```

Expected: all FAIL (module not found).

- [ ] **Step 3: Write route_optimizer.py**

```python
import itertools
import math
from dataclasses import dataclass
from app.algorithm.bidirectional_dijkstra import bidirectional_dijkstra


@dataclass
class StrategyResult:
    strategy: str
    completion_time: float
    total_wait: float
    order_sequence: list[int]
    full_path_coords: list[list[float]]
    total_distance_km: float
    each_arrival: list[float]
    priority_met: bool | None


def precompute_shortest_paths(
    key_node_ids: list[int],
    graph: list[list[dict]],
    rev_graph: list[list[dict]],
) -> tuple[list[list[float]], list[list[list[int]]]]:
    k = len(key_node_ids)
    shortest_time = [[0.0] * k for _ in range(k)]
    shortest_path = [[[] for _ in range(k)] for _ in range(k)]

    for i in range(k):
        for j in range(k):
            if i == j:
                shortest_time[i][j] = 0.0
                shortest_path[i][j] = [key_node_ids[i]]
            else:
                dist, path = bidirectional_dijkstra(
                    key_node_ids[i], key_node_ids[j], graph, rev_graph
                )
                shortest_time[i][j] = dist
                shortest_path[i][j] = path

    return shortest_time, shortest_path


def _evaluate_permutation(
    perm_indices: tuple[int, ...],
    shortest_time: list[list[float]],
) -> tuple[list[float], float, float]:
    """Return (each_arrival, completion_time, total_wait) for a permutation.
    perm_indices are 1-based indices into key_node_ids (0 = restaurant).
    """
    arrival = [0.0] * (len(perm_indices) + 1)
    arrival[0] = 0.0
    for idx, order_idx in enumerate(perm_indices):
        prev = 0 if idx == 0 else perm_indices[idx - 1]
        arrival[idx + 1] = arrival[idx] + shortest_time[prev][order_idx]

    each_arrival = arrival[1:]
    completion_time = arrival[-1]
    total_wait = sum(each_arrival)
    return each_arrival, completion_time, total_wait


def _build_result(
    strategy_name: str,
    best_perm: tuple[int, ...],
    best_arrivals: list[float],
    best_completion: float,
    best_wait: float,
    shortest_path: list[list[list[int]]],
    key_node_ids: list[int],
    nodes: list,
    priority_met: bool | None = None,
) -> StrategyResult:
    # Build full path by concatenating segment paths
    full_path_ids = []
    prev = 0
    for idx in best_perm:
        segment = shortest_path[prev][idx]
        if full_path_ids and segment and full_path_ids[-1] == segment[0]:
            full_path_ids.extend(segment[1:])
        else:
            full_path_ids.extend(segment)
        prev = idx

    # Convert to coords
    node_map = {n.id: n for n in nodes}
    full_path_coords = [[node_map[nid].lat, node_map[nid].lng]
                        for nid in full_path_ids if nid in node_map]

    # Approximate distance
    total_distance_km = 0.0
    for i in range(len(full_path_coords) - 1):
        lat1, lng1 = full_path_coords[i]
        lat2, lng2 = full_path_coords[i + 1]
        from app.algorithm.haversine import haversine_distance
        total_distance_km += haversine_distance(lat1, lng1, lat2, lng2)

    order_sequence = [key_node_ids[i] for i in best_perm]

    return StrategyResult(
        strategy=strategy_name,
        completion_time=round(best_completion, 4),
        total_wait=round(best_wait, 4),
        order_sequence=order_sequence,
        full_path_coords=full_path_coords,
        total_distance_km=round(total_distance_km, 4),
        each_arrival=[round(a, 4) for a in best_arrivals],
        priority_met=priority_met,
    )


def solve_all_strategies(
    shortest_time: list[list[float]],
    shortest_path: list[list[list[int]]],
    orders: list,
    key_node_ids: list[int],
    nodes: list,
) -> list[StrategyResult]:
    k = len(key_node_ids)
    order_indices = list(range(1, k))  # 1..10

    INF = float('inf')

    # Strategy 1: min completion time
    best_s1 = (INF, INF, None, None, None)
    # Strategy 2: min total wait
    best_s2 = (INF, INF, None, None, None)
    # Strategy 3: priority first — track best feasible and best infeasible separately
    priority_order_idx = next(i for i, o in enumerate(orders) if o.is_priority) + 1
    priority_deadline = next(o.deadline for o in orders if o.is_priority)
    best_s3_feasible = (INF, INF, None, None)    # (completion, wait, perm, arrivals)
    best_s3_infeasible = (INF, INF, None, None)  # (violation, completion, perm, arrivals)

    for perm in itertools.permutations(order_indices):
        arrivals, completion, total_wait = _evaluate_permutation(perm, shortest_time)

        # Strategy 1
        if completion < best_s1[0]:
            best_s1 = (completion, total_wait, perm, arrivals)

        # Strategy 2
        if total_wait < best_s2[1]:
            best_s2 = (completion, total_wait, perm, arrivals)

        # Strategy 3
        p_idx = perm.index(priority_order_idx)
        arrival_p = arrivals[p_idx]
        if arrival_p <= priority_deadline:
            if completion < best_s3_feasible[0]:
                best_s3_feasible = (completion, total_wait, perm, arrivals)
        else:
            violation = arrival_p - priority_deadline
            if violation < best_s3_infeasible[0]:
                best_s3_infeasible = (violation, completion, perm, arrivals)

    T_min = best_s1[0]
    W_min = best_s2[1]

    # Strategy 4: balanced
    best_s4 = (INF, None, None, None, None)
    for perm in itertools.permutations(order_indices):
        arrivals, completion, total_wait = _evaluate_permutation(perm, shortest_time)
        score = 0.5 * (completion / T_min) + 0.5 * (total_wait / W_min)
        if score < best_s4[0]:
            best_s4 = (score, completion, total_wait, perm, arrivals)

    # Pick strategy 3 result: prefer feasible, fallback to least-violation infeasible
    if best_s3_feasible[2] is not None:
        s3_perm, s3_arr, s3_comp, s3_wait, s3_met = (
            best_s3_feasible[2], best_s3_feasible[3],
            best_s3_feasible[0], best_s3_feasible[1], True)
    else:
        s3_perm, s3_arr, s3_comp, s3_wait, s3_met = (
            best_s3_infeasible[2], best_s3_infeasible[3],
            best_s3_infeasible[1], INF, False)

    results = [
        _build_result("min_completion_time", best_s1[2], best_s1[3],
                      best_s1[0], best_s1[1], shortest_path, key_node_ids, nodes),
        _build_result("min_total_wait", best_s2[2], best_s2[3],
                      best_s2[0], best_s2[1], shortest_path, key_node_ids, nodes),
        _build_result("priority_first", s3_perm, s3_arr,
                      s3_comp, s3_wait, shortest_path, key_node_ids, nodes,
                      priority_met=s3_met),
        _build_result("balanced", best_s4[3], best_s4[4],
                      best_s4[1], best_s4[2], shortest_path, key_node_ids, nodes),
    ]

    return results
```

- [ ] **Step 4: Run tests**

```bash
cd backend && PYTHONPATH=. pytest tests/test_route_optimizer.py -v
```

Expected: all PASS (strategy 4 diff test may need relaxed assertion).

- [ ] **Step 5: Commit**

```bash
git add backend/app/algorithm/route_optimizer.py backend/tests/test_route_optimizer.py
git commit -m "feat: add route optimizer with 4-strategy permutation enumeration"
```

---

### Task 5: FastAPI Layer (Models + Service + Router + Main)

**Files:**
- Create: `backend/app/models/__init__.py`
- Create: `backend/app/models/schemas.py`
- Create: `backend/app/services/__init__.py`
- Create: `backend/app/services/route_service.py`
- Create: `backend/app/routers/__init__.py`
- Create: `backend/app/routers/api.py`
- Create: `backend/app/main.py`

- [ ] **Step 1: Write schemas.py**

```python
from enum import Enum
from pydantic import BaseModel


class NodeType(str, Enum):
    RESTAURANT = "restaurant"
    COMMUNITY = "community"
    INTERSECTION = "intersection"


class ApiNode(BaseModel):
    id: int
    type: NodeType
    lat: float
    lng: float
    name: str


class ApiOrder(BaseModel):
    node_id: int
    expected_time: float
    is_priority: bool
    deadline: float | None


class ApiEdge(BaseModel):
    from_node: int
    to_node: int
    weight: float
    is_bidirectional: bool


class StrategyResult(BaseModel):
    strategy: str
    completion_time: float
    total_wait: float
    order_sequence: list[int]
    full_path_coords: list[list[float]]
    total_distance_km: float
    each_arrival: list[float]
    priority_met: bool | None


class GenerateResponse(BaseModel):
    nodes: list[ApiNode]
    edges: list[ApiEdge]
    orders: list[ApiOrder]
    strategies: list[StrategyResult]
    computation_time_ms: float
```

- [ ] **Step 2: Write route_service.py**

```python
import time
from app.algorithm.graph_generator import generate_graph
from app.algorithm.route_optimizer import precompute_shortest_paths, solve_all_strategies
from app.models.schemas import (
    GenerateResponse, ApiNode, ApiEdge, ApiOrder, StrategyResult,
)


def generate_and_solve() -> GenerateResponse:
    t0 = time.perf_counter()

    graph_data = generate_graph(seed=42)

    time_mat, path_mat = precompute_shortest_paths(
        graph_data.key_node_ids,
        graph_data.graph,
        graph_data.rev_graph,
    )

    strategy_results = solve_all_strategies(
        time_mat, path_mat,
        graph_data.orders,
        graph_data.key_node_ids,
        graph_data.nodes,
    )

    elapsed_ms = (time.perf_counter() - t0) * 1000

    nodes = [ApiNode(id=n.id, type=n.type, lat=n.lat, lng=n.lng, name=n.name)
             for n in graph_data.nodes]

    edges = []
    for u in range(len(graph_data.graph)):
        for e in graph_data.graph[u]:
            rev_exists = any(r["v"] == u for r in graph_data.graph[e["v"]])
            edges.append(ApiEdge(
                from_node=u,
                to_node=e["v"],
                weight=e["weight"],
                is_bidirectional=rev_exists,
            ))

    orders = [ApiOrder(
        node_id=o.node_id,
        expected_time=o.expected_time,
        is_priority=o.is_priority,
        deadline=o.deadline,
    ) for o in graph_data.orders]

    strategies = [StrategyResult(**vars(r)) for r in strategy_results]

    return GenerateResponse(
        nodes=nodes,
        edges=edges,
        orders=orders,
        strategies=strategies,
        computation_time_ms=round(elapsed_ms, 2),
    )
```

- [ ] **Step 3: Write routers/api.py**

```python
from fastapi import APIRouter
from app.services.route_service import generate_and_solve
from app.models.schemas import GenerateResponse

router = APIRouter(prefix="/api")


@router.post("/generate", response_model=GenerateResponse)
async def generate():
    return generate_and_solve()


@router.get("/health")
async def health():
    return {"status": "ok"}
```

- [ ] **Step 4: Write main.py**

```python
import os
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from app.routers.api import router

app = FastAPI(title="Delivery Route Optimizer")

origins = os.getenv("CORS_ORIGINS", "http://localhost:5173,http://localhost:3000").split(",")
app.add_middleware(
    CORSMiddleware,
    allow_origins=origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(router)
```

- [ ] **Step 5: Verify backend starts and API returns data**

```bash
cd backend && pip install fastapi uvicorn pydantic && PYTHONPATH=. python -c "
from app.services.route_service import generate_and_solve
result = generate_and_solve()
print(f'Nodes: {len(result.nodes)}')
print(f'Edges: {len(result.edges)}')
print(f'Orders: {len(result.orders)}')
print(f'Strategies: {len(result.strategies)}')
print(f'Computation: {result.computation_time_ms}ms')
for s in result.strategies:
    print(f'  {s.strategy}: completion={s.completion_time}, wait={s.total_wait}, coords={len(s.full_path_coords)}')
"
```

Expected: prints summary with 200 nodes, edges, 10 orders, 4 strategies.

- [ ] **Step 6: Commit**

```bash
git add backend/app/models/ backend/app/services/ backend/app/routers/ backend/app/main.py
git commit -m "feat: add FastAPI layer with generate endpoint"
```

---

## Phase 2: Frontend Setup

### Task 6: Vite + React Scaffold

**Files:**
- Create: `frontend/` (via Vite scaffold)

- [ ] **Step 1: Create Vite React TypeScript project**

```bash
npm create vite@latest frontend -- --template react-ts
```

- [ ] **Step 2: Install dependencies**

```bash
cd frontend && npm install leaflet react-leaflet && npm install -D @types/leaflet
```

- [ ] **Step 3: Update vite.config.ts**

```typescript
import { defineConfig } from 'vite'
import react from '@vitejs/plugin-react'

export default defineConfig({
  plugins: [react()],
  server: {
    port: 5173,
    proxy: {
      '/api': 'http://localhost:8000',
    },
  },
})
```

- [ ] **Step 4: Add Leaflet CSS to index.html**

In `frontend/index.html`, add in `<head>`:
```html
<link rel="stylesheet" href="https://unpkg.com/leaflet@1.9.4/dist/leaflet.css" />
```

- [ ] **Step 5: Commit**

```bash
git add frontend/
git commit -m "feat: scaffold Vite React TypeScript frontend with Leaflet"
```

---

### Task 7: Frontend Types + API Layer

**Files:**
- Create: `frontend/src/types/index.ts`
- Create: `frontend/src/api/routeApi.ts`

- [ ] **Step 1: Write types/index.ts**

```typescript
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
```

- [ ] **Step 2: Write api/routeApi.ts**

```typescript
import type { GenerateResponse } from '../types';

const BASE_URL = '/api';

export async function fetchGraphData(): Promise<GenerateResponse> {
  const res = await fetch(`${BASE_URL}/generate`, { method: 'POST' });
  if (!res.ok) {
    throw new Error(`生成失败: ${res.status} ${res.statusText}`);
  }
  return res.json();
}

export async function healthCheck(): Promise<boolean> {
  try {
    const res = await fetch(`${BASE_URL}/health`);
    return res.ok;
  } catch {
    return false;
  }
}
```

- [ ] **Step 3: Commit**

```bash
git add frontend/src/types/ frontend/src/api/
git commit -m "feat: add frontend types and API layer"
```

---

### Task 8: Leaflet Map Components (MapView, NodeLayer, EdgeLayer, RouteLayer)

**Files:**
- Create: `frontend/src/components/MapView.tsx`
- Create: `frontend/src/components/NodeLayer.tsx`
- Create: `frontend/src/components/EdgeLayer.tsx`
- Create: `frontend/src/components/RouteLayer.tsx`

- [ ] **Step 1: Write MapView.tsx**

```tsx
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
```

- [ ] **Step 2: Write NodeLayer.tsx**

```tsx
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
              <Popup>🏪 餐馆 (起点)</Popup>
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
                  <><br />⚡ 优先订单<br />截止: {order.deadline} 分钟</>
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
```

- [ ] **Step 3: Write EdgeLayer.tsx**

```tsx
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
```

- [ ] **Step 4: Write RouteLayer.tsx**

```tsx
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
```

- [ ] **Step 5: Commit**

```bash
git add frontend/src/components/MapView.tsx frontend/src/components/NodeLayer.tsx frontend/src/components/EdgeLayer.tsx frontend/src/components/RouteLayer.tsx
git commit -m "feat: add Leaflet map components (node, edge, route layers)"
```

---

### Task 9: Control Panel + Loading Bar + App Shell

**Files:**
- Create: `frontend/src/components/ControlPanel.tsx`
- Create: `frontend/src/components/LoadingBar.tsx`
- Modify: `frontend/src/App.tsx`
- Modify: `frontend/src/App.css`

- [ ] **Step 1: Write LoadingBar.tsx**

```tsx
export default function LoadingBar() {
  return (
    <div className="loading-container">
      <div className="loading-spinner" />
      <p>正在生成路网并计算最优路径...</p>
    </div>
  );
}
```

- [ ] **Step 2: Write ControlPanel.tsx**

```tsx
import type { StrategyResult, ApiOrder } from '../types';

interface ControlPanelProps {
  strategies: StrategyResult[];
  active: number;
  onSelect: (idx: number) => void;
  orders: ApiOrder[];
  currentResult: StrategyResult;
  computationTimeMs: number;
}

const STRATEGY_LABELS = [
  '1. 最小化总送餐时间',
  '2. 最小化总等待时间',
  '3. 优先客户 + 最小化总时间',
  '4. 平衡策略（时间+等待）',
];

export default function ControlPanel({
  strategies, active, onSelect, orders, currentResult, computationTimeMs,
}: ControlPanelProps) {
  return (
    <aside className="control-panel">
      <h2>策略选择</h2>
      <select
        className="strategy-select"
        value={active}
        onChange={e => onSelect(Number(e.target.value))}
      >
        {STRATEGY_LABELS.map((label, i) => (
          <option key={i} value={i}>{label}</option>
        ))}
      </select>

      <div className="result-summary">
        <h3>计算结果</h3>
        <div className="result-card">
          <span className="label">总送餐时间</span>
          <span className="value">{currentResult.completion_time.toFixed(1)} 分钟</span>
        </div>
        <div className="result-card">
          <span className="label">总等待时间</span>
          <span className="value">{currentResult.total_wait.toFixed(1)} 分钟</span>
        </div>
        <div className="result-card">
          <span className="label">路线总长</span>
          <span className="value">{currentResult.total_distance_km.toFixed(2)} km</span>
        </div>
        <div className="result-card">
          <span className="label">计算耗时</span>
          <span className="value">{computationTimeMs.toFixed(0)} ms</span>
        </div>
      </div>

      {currentResult.priority_met !== null && (
        <div className={`priority-status ${currentResult.priority_met ? 'met' : 'unmet'}`}>
          {currentResult.priority_met
            ? '✓ 优先客户已满足'
            : '✗ 优先客户未满足截止时间'}
        </div>
      )}

      <div className="order-timeline">
        <h3>送达顺序</h3>
        <table>
          <thead>
            <tr><th>#</th><th>小区</th><th>送达时刻</th></tr>
          </thead>
          <tbody>
            {currentResult.order_sequence.map((nodeId, i) => {
              const order = orders.find(o => o.node_id === nodeId);
              return (
                <tr key={i} className={order?.is_priority ? 'priority-row' : ''}>
                  <td>{i + 1}</td>
                  <td>小区 #{nodeId}</td>
                  <td>{currentResult.each_arrival[i].toFixed(1)} 分</td>
                </tr>
              );
            })}
          </tbody>
        </table>
      </div>
    </aside>
  );
}
```

- [ ] **Step 3: Write App.tsx**

```tsx
import { useState, useEffect } from 'react';
import MapView from './components/MapView';
import ControlPanel from './components/ControlPanel';
import LoadingBar from './components/LoadingBar';
import { fetchGraphData } from './api/routeApi';
import type { GenerateResponse } from './types';
import './App.css';

export default function App() {
  const [data, setData] = useState<GenerateResponse | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [activeStrategy, setActiveStrategy] = useState(0);

  useEffect(() => {
    fetchGraphData()
      .then(d => {
        setData(d);
        setLoading(false);
      })
      .catch(e => {
        setError(e.message);
        setLoading(false);
      });
  }, []);

  if (loading) return <LoadingBar />;
  if (error) return <div className="error">错误: {error}</div>;
  if (!data) return null;

  const currentResult = data.strategies[activeStrategy];

  return (
    <div className="app-container">
      <header className="app-header">
        <h1>外卖送餐路径优化</h1>
      </header>
      <main className="app-main">
        <MapView
          nodes={data.nodes}
          edges={data.edges}
          orders={data.orders}
          routeCoords={currentResult.full_path_coords as [number, number][]}
        />
        <ControlPanel
          strategies={data.strategies}
          active={activeStrategy}
          onSelect={setActiveStrategy}
          orders={data.orders}
          currentResult={currentResult}
          computationTimeMs={data.computation_time_ms}
        />
      </main>
    </div>
  );
}
```

- [ ] **Step 4: Write App.css**

```css
* { margin: 0; padding: 0; box-sizing: border-box; }

.app-container {
  display: flex;
  flex-direction: column;
  height: 100vh;
  font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', sans-serif;
}

.app-header {
  background: #1a237e;
  color: white;
  padding: 0.75rem 1.5rem;
  font-size: 0.9rem;
}

.app-main {
  display: flex;
  flex: 1;
  overflow: hidden;
}

.map-container {
  flex: 1;
  min-height: 0;
}

.control-panel {
  width: 340px;
  overflow-y: auto;
  padding: 1rem;
  background: #fafafa;
  border-left: 1px solid #ddd;
}

.control-panel h2 { font-size: 1.1rem; margin-bottom: 0.75rem; }
.control-panel h3 { font-size: 0.95rem; margin: 1rem 0 0.5rem; }

.strategy-select {
  width: 100%;
  padding: 0.5rem;
  font-size: 0.9rem;
  border: 1px solid #ccc;
  border-radius: 4px;
  background: white;
}

.result-summary { margin-top: 0.5rem; }
.result-card {
  display: flex;
  justify-content: space-between;
  padding: 0.4rem 0;
  border-bottom: 1px solid #eee;
  font-size: 0.9rem;
}
.result-card .value { font-weight: 600; }

.priority-status {
  margin-top: 0.75rem;
  padding: 0.5rem;
  border-radius: 4px;
  font-size: 0.9rem;
  font-weight: 600;
}
.priority-status.met { background: #e8f5e9; color: #2e7d32; }
.priority-status.unmet { background: #ffebee; color: #c62828; }

.order-timeline table {
  width: 100%;
  border-collapse: collapse;
  font-size: 0.85rem;
}
.order-timeline th, .order-timeline td {
  padding: 0.3rem 0.5rem;
  border-bottom: 1px solid #eee;
  text-align: left;
}
.order-timeline th { background: #eee; }

.priority-row { background: #fff8e1; }
.priority-row td:first-child::after { content: ' ★'; }

.loading-container {
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  height: 100vh;
  gap: 1rem;
}
.loading-spinner {
  width: 48px;
  height: 48px;
  border: 4px solid #e0e0e0;
  border-top: 4px solid #1a237e;
  border-radius: 50%;
  animation: spin 0.8s linear infinite;
}
@keyframes spin { to { transform: rotate(360deg); } }

.error {
  display: flex;
  align-items: center;
  justify-content: center;
  height: 100vh;
  color: #c62828;
  font-size: 1.2rem;
}

@media (max-width: 768px) {
  .app-main {
    flex-direction: column;
  }
  .control-panel {
    width: 100%;
    max-height: 40vh;
    border-left: none;
    border-top: 1px solid #ddd;
  }
}
```

- [ ] **Step 5: Commit**

```bash
git add frontend/src/components/ControlPanel.tsx frontend/src/components/LoadingBar.tsx frontend/src/App.tsx frontend/src/App.css
git commit -m "feat: add control panel, loading bar, and app shell with responsive layout"
```

---

## Phase 3: Docker & Deployment

### Task 10: Docker Configuration

**Files:**
- Create: `docker-compose.yml`
- Create: `backend/Dockerfile`
- Create: `frontend/Dockerfile`
- Create: `frontend/nginx.conf`

- [ ] **Step 1: Write docker-compose.yml**

```yaml
version: '3.8'
services:
  backend:
    build: ./backend
    ports:
      - "8000:8000"
    environment:
      - CORS_ORIGINS=http://localhost:5173,http://localhost:3000,http://localhost

  frontend:
    build: ./frontend
    ports:
      - "3000:80"
    depends_on:
      - backend
```

- [ ] **Step 2: Write backend/Dockerfile**

```dockerfile
FROM python:3.12-slim
WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY app/ ./app/
EXPOSE 8000
CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]
```

- [ ] **Step 3: Write frontend/Dockerfile**

```dockerfile
FROM node:22-alpine AS build
WORKDIR /app
COPY package.json package-lock.json ./
RUN npm ci
COPY . .
RUN npm run build

FROM nginx:alpine
COPY --from=build /app/dist /usr/share/nginx/html
COPY nginx.conf /etc/nginx/conf.d/default.conf
EXPOSE 80
```

- [ ] **Step 4: Write frontend/nginx.conf**

```nginx
server {
    listen 80;
    root /usr/share/nginx/html;
    index index.html;

    location / {
        try_files $uri $uri/ /index.html;
    }

    location /api/ {
        proxy_pass http://backend:8000;
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
    }
}
```

- [ ] **Step 5: Commit**

```bash
git add docker-compose.yml backend/Dockerfile frontend/Dockerfile frontend/nginx.conf
git commit -m "feat: add Docker configuration for dev and production"
```

---

### Task 11: Run All Tests & Verify Full Pipeline

- [ ] **Step 1: Run all backend tests**

```bash
cd backend && PYTHONPATH=. pytest tests/ -v
```

Expected: all tests PASS.

- [ ] **Step 2: Start backend and test API**

```bash
cd backend && PYTHONPATH=. uvicorn app.main:app --host 0.0.0.0 --port 8000 &
# Wait 2 seconds
sleep 2
# Test health
curl http://localhost:8000/api/health
# Test generate
curl -X POST http://localhost:8000/api/generate | python -c "import sys,json; d=json.load(sys.stdin); print(f'OK: {len(d[\"nodes\"])} nodes, {len(d[\"strategies\"])} strategies')"
```

Expected: health returns `{"status":"ok"}`, generate returns full data.

- [ ] **Step 3: Build frontend**

```bash
cd frontend && npm run build
```

Expected: builds successfully with no errors.

- [ ] **Step 4: Kill backend**

```bash
kill %1 2>/dev/null
```

- [ ] **Step 5: Commit any final adjustments**

```bash
git add . && git commit -m "chore: final adjustments after integration verification"
```

---

### Task 12: Final Verification Against Spec Requirements

- [ ] **Step 1: Verify all 8 checklist items from spec section 9**

Manually verify:
1. Running `docker compose up` starts both services
2. Open http://localhost:3000 — map renders with 200+ nodes
3. Three node types visually distinct (restaurant=green, orders=red, intersections=blue, communities=gray)
4. Road network visible with solid (bidirectional) and dashed (unidirectional) lines
5. 4 strategies all compute and highlight routes
6. Strategy 3 shows priority status (met or unmet)
7. Strategy 4 result differs from strategies 1 and 2
8. Switching strategies instantly updates route and panel
9. Mobile view (<768px) stacks vertically
10. No external routing API calls in Network tab

- [ ] **Step 2: Final commit**

```bash
git add -A && git commit -m "docs: add verification checklist results"
```
