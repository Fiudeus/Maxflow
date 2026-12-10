import pytest

from flow import Graph


@pytest.fixture
def graph() -> Graph:
    network = Graph()
    network.add_vertex()
    network.add_vertex()
    return network


def test_add_vertex_assigns_an_id_and_stores_the_vertex() -> None:
    graph = Graph()

    assert graph.add_vertex() == 1
    assert graph.add_vertex() == 2
    assert graph.vertices == {1, 2}


def test_add_edge_stores_direction_and_capacity(graph: Graph) -> None:
    edge = graph.add_edge(1, 2, 10)

    assert (edge.source, edge.target, edge.capacity) == (1, 2, 10)
    assert graph.edges == (edge,)


def test_opposite_directions_have_distinct_edge_ids(graph: Graph) -> None:
    forward = graph.add_edge(1, 2, 10)
    backward = graph.add_edge(2, 1, 0)

    assert forward.id != backward.id
    assert graph.edges == (forward, backward)
    assert backward.capacity == 0


@pytest.mark.parametrize("source,target", [(3, 2), (1, 3)])
def test_edge_requires_existing_vertices(graph: Graph, source: int, target: int) -> None:
    with pytest.raises(ValueError):
        graph.add_edge(source, target, 10)

    assert graph.edges == ()


@pytest.mark.parametrize("source,target", [(1.0, 2), (True, 2), (2, 1.0), (2, True)])
def test_vertex_ids_must_be_integers(graph: Graph, source: object, target: object) -> None:
    with pytest.raises(TypeError):
        graph.add_edge(source, target, 10)

    assert graph.edges == ()


@pytest.mark.parametrize("capacity,error", [(-1, ValueError), (2.5, TypeError), (True, TypeError)])
def test_capacity_must_be_a_non_negative_integer(
    graph: Graph, capacity: object, error: type[Exception]
) -> None:
    with pytest.raises(error):
        graph.add_edge(1, 2, capacity)

    assert graph.edges == ()


def test_self_loop_is_rejected(graph: Graph) -> None:
    with pytest.raises(ValueError):
        graph.add_edge(1, 1, 10)

    assert graph.edges == ()


def test_duplicate_edge_does_not_replace_original(graph: Graph) -> None:
    original = graph.add_edge(1, 2, 10)

    with pytest.raises(ValueError):
        graph.add_edge(1, 2, 20)

    assert graph.edges == (original,)
