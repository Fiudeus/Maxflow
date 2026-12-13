import pytest

from flow import generate_graph


@pytest.mark.parametrize("vertex_count", [0, 1, 4])
def test_generate_graph_without_edges_preserves_all_vertices(vertex_count: int) -> None:
    graph = generate_graph(vertex_count, 0)

    assert graph.vertices == set(range(1, vertex_count + 1))
    assert graph.edges == ()


def test_complete_graph_contains_each_direction_once() -> None:
    graph = generate_graph(4, 12)

    assert graph.edge_count == 12
    assert {(edge.source, edge.target) for edge in graph.edges} == {
        (a, b) for a in range(1, 5) for b in range(1, 5) if a != b
    }


@pytest.mark.parametrize("vertex_count,edge_count", [(4, 5), (10_000, 30)])
def test_generate_graph_has_requested_size_and_valid_edges(
    vertex_count: int, edge_count: int
) -> None:
    graph = generate_graph(vertex_count, edge_count)

    assert graph.vertex_count == vertex_count
    assert graph.edge_count == edge_count
    assert len({(edge.source, edge.target) for edge in graph.edges}) == edge_count
    for edge in graph.edges:
        assert graph.has_vertex(edge.source) and graph.has_vertex(edge.target)
        assert edge.source != edge.target
        assert type(edge.capacity) is int and 1 <= edge.capacity <= 10


@pytest.mark.parametrize(
    "vertex_count,edge_count", [(-1, 0), (4, -1), (0, 1), (1, 1), (4, 13)]
)
def test_generate_graph_rejects_impossible_sizes(vertex_count: int, edge_count: int) -> None:
    with pytest.raises(ValueError):
        generate_graph(vertex_count, edge_count)


@pytest.mark.parametrize("vertex_count,edge_count", [(True, 0), (4, False), (4.0, 2), (4, 2.5)])
def test_generate_graph_requires_integer_sizes(vertex_count: object, edge_count: object) -> None:
    with pytest.raises(TypeError):
        generate_graph(vertex_count, edge_count)
