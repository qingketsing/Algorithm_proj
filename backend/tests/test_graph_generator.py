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
        for i in range(50):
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
        assert data.key_node_ids[0] == 0
        for oid in data.key_node_ids[1:]:
            assert any(o.node_id == oid for o in data.orders)
