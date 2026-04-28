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
    full_path_ids = []
    prev = 0
    for idx in best_perm:
        segment = shortest_path[prev][idx]
        if full_path_ids and segment and full_path_ids[-1] == segment[0]:
            full_path_ids.extend(segment[1:])
        else:
            full_path_ids.extend(segment)
        prev = idx

    node_map = {n.id: n for n in nodes}
    full_path_coords = [[node_map[nid].lat, node_map[nid].lng]
                        for nid in full_path_ids if nid in node_map]

    from app.algorithm.haversine import haversine_distance
    total_distance_km = 0.0
    for i in range(len(full_path_coords) - 1):
        total_distance_km += haversine_distance(
            full_path_coords[i][0], full_path_coords[i][1],
            full_path_coords[i + 1][0], full_path_coords[i + 1][1],
        )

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
    order_indices = list(range(1, k))
    INF = float('inf')

    priority_order_idx = next(i for i, o in enumerate(orders) if o.is_priority) + 1
    priority_deadline = next(o.deadline for o in orders if o.is_priority)

    # === Pass 1: fast scan to find T_min and W_min ===
    T_min = INF
    W_min = INF
    for perm in itertools.permutations(order_indices):
        arrival = 0.0
        total_wait = 0.0
        prev = 0
        for oi in perm:
            arrival += shortest_time[prev][oi]
            total_wait += arrival
            prev = oi
        if arrival < T_min:
            T_min = arrival
        if total_wait < W_min:
            W_min = total_wait

    # === Pass 2: full evaluation of all 4 strategies ===
    best_s1 = (INF, INF, None, None)    # (completion, wait, perm, arrivals_list)
    best_s2 = (INF, INF, None, None)
    best_s3_feasible = (INF, INF, None, None)
    best_s3_infeasible = (INF, INF, None, None)
    best_s4 = (INF, None, None, None, None)  # (score, completion, wait, perm, arrivals_list)

    for perm in itertools.permutations(order_indices):
        # Inline evaluation — no function call, no extra list creation in hot path
        arrival = 0.0
        prev = 0
        arrivals_list = [0.0] * len(order_indices)
        total_wait = 0.0
        for idx, oi in enumerate(perm):
            arrival += shortest_time[prev][oi]
            arrivals_list[idx] = arrival
            total_wait += arrival
            prev = oi
        completion = arrival

        # Strategy 1
        if completion < best_s1[0]:
            best_s1 = (completion, total_wait, perm, arrivals_list)

        # Strategy 2
        if total_wait < best_s2[1]:
            best_s2 = (completion, total_wait, perm, arrivals_list)

        # Strategy 3
        p_idx = perm.index(priority_order_idx)
        arrival_p = arrivals_list[p_idx]
        if arrival_p <= priority_deadline:
            if completion < best_s3_feasible[0]:
                best_s3_feasible = (completion, total_wait, perm, arrivals_list)
        else:
            violation = arrival_p - priority_deadline
            if violation < best_s3_infeasible[0]:
                best_s3_infeasible = (violation, completion, perm, arrivals_list)

        # Strategy 4: balanced
        score = 0.5 * (completion / T_min) + 0.5 * (total_wait / W_min)
        if score < best_s4[0]:
            best_s4 = (score, completion, total_wait, perm, arrivals_list)

    # Pick strategy 3 result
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
