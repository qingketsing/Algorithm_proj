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
        dist, path = bidirectional_dijkstra(3, 0, graph, rev_graph)
        assert math.isinf(dist)
        assert path == []

    def test_shortest_path_chosen(self):
        graph, rev_graph = build_undirected_graph()
        dist, path = bidirectional_dijkstra(0, 2, graph, rev_graph)
        assert dist == 8.0
        assert path == [0, 1, 2]

    def test_one_way_edge_respected(self):
        n = 3
        graph = [[] for _ in range(n)]
        rev_graph = [[] for _ in range(n)]
        graph[0].append({"v": 1, "weight": 1.0})
        rev_graph[1].append({"v": 0, "weight": 1.0})
        graph[1].append({"v": 2, "weight": 1.0})
        rev_graph[2].append({"v": 1, "weight": 1.0})
        graph[2].append({"v": 1, "weight": 1.0})
        rev_graph[1].append({"v": 2, "weight": 1.0})

        dist, path = bidirectional_dijkstra(0, 2, graph, rev_graph)
        assert dist == 2.0
        assert path == [0, 1, 2]

        dist, path = bidirectional_dijkstra(2, 0, graph, rev_graph)
        assert math.isinf(dist)

    def test_consistency_with_unidirectional_dijkstra(self):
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
