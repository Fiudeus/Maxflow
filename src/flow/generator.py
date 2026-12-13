import random

from .network import Graph


def generate_graph(vertex_count: int, edge_count: int) -> Graph:
    """Generate a directed graph with random integer capacities from 1 to 10."""
    if type(vertex_count) is not int or type(edge_count) is not int:
        raise TypeError("Vertex and edge counts must be integers")
    if vertex_count < 0 or edge_count < 0:
        raise ValueError("Vertex and edge counts must be non-negative")

    max_edges = vertex_count * (vertex_count - 1)
    if edge_count > max_edges:
        raise ValueError(f"At most {max_edges} edges are possible for {vertex_count} vertices")

    graph = Graph()
    for _ in range(vertex_count):
        graph.add_vertex()

    # Each source has a block of targets that skips the source itself.
    for index in random.sample(range(max_edges), edge_count):
        source, target = divmod(index, vertex_count - 1)
        if target >= source:
            target += 1
        graph.add_edge(source + 1, target + 1, random.randint(1, 10))

    return graph
