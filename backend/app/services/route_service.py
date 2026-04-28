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
