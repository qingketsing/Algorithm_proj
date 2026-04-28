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
    nodes.append(Node(id=0, type="restaurant",
                      lat=center_lat + random.uniform(-spread, spread),
                      lng=center_lng + random.uniform(-spread, spread),
                      name="restaurant_0"))
    for i in range(1, community_count + 1):
        nodes.append(Node(id=i, type="community",
                          lat=center_lat + random.uniform(-spread, spread),
                          lng=center_lng + random.uniform(-spread, spread),
                          name=f"community_{i}"))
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

    def all_neighbors(node_id):
        out_nbrs = {e["v"] for e in graph[node_id]}
        in_nbrs = {e["v"] for e in rev_graph[node_id]}
        return out_nbrs | in_nbrs

    for i in range(n):
        current_neighbors = all_neighbors(i)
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
