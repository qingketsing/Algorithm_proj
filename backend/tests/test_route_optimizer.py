import pytest
import math
from app.algorithm.route_optimizer import (
    precompute_shortest_paths,
    solve_all_strategies,
    StrategyResult,
)
from app.algorithm.graph_generator import generate_graph, Order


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

    def test_precompute_all_finite(self, graph_data, precomputed):
        time_mat, _ = precomputed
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
        assert s3.priority_met is not None
        assert s3.order_sequence is not None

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
        data = generate_graph(node_count=30, community_count=5, seed=123)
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
