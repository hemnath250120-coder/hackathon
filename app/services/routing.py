"""Shortest-path routing over a road network with blocked segments."""

import heapq

from app.services.geo import distance_m

Point = tuple[float, float]
Graph = dict[Point, list[tuple[Point, float]]]

MAX_ACCESS_M = 500.0


def build_graph(roads: list[dict]) -> Graph:
    """Build an undirected graph, leaving out blocked road segments."""
    graph: Graph = {}
    for road in roads:
        start = (road["lat1"], road["lon1"])
        end = (road["lat2"], road["lon2"])
        graph.setdefault(start, [])
        graph.setdefault(end, [])
        if not road["blocked"]:
            length = distance_m(*start, *end)
            graph[start].append((end, length))
            graph[end].append((start, length))
    return graph


def shortest_route(graph: Graph, start: Point, end: Point) -> tuple[float, list[Point]] | None:
    """Return ``(metres, path)`` or ``None`` if no open road connects the points.

    Points further than ``MAX_ACCESS_M`` from any road node are unreachable.
    """
    if not graph:
        return None
    source = min(graph, key=lambda node: distance_m(*start, *node))
    target = min(graph, key=lambda node: distance_m(*end, *node))
    access = distance_m(*start, *source)
    egress = distance_m(*end, *target)
    if max(access, egress) > MAX_ACCESS_M:
        return None
    queue = [(0.0, source, [source])]
    seen: set[Point] = set()
    while queue:
        travelled, node, path = heapq.heappop(queue)
        if node == target:
            return access + travelled + egress, [start, *path, end]
        if node in seen:
            continue
        seen.add(node)
        for neighbour, length in graph[node]:
            heapq.heappush(queue, (travelled + length, neighbour, [*path, neighbour]))
    return None
