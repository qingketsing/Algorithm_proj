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
