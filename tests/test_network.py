import pytest

from flow import Edge, Graph


@pytest.fixture
def graph() -> Graph:
    network = Graph()
    network.add_vertex()
    network.add_vertex()
    return network


def test_empty_records_start_both_id_sequences_at_one() -> None:
    graph = Graph.from_records([], [])
    assert graph.add_vertex() == 1
    assert graph.add_vertex() == 2
    assert graph.add_edge(1, 2, 0).id == 1


def test_from_records_preserves_order_and_continues_each_id_sequence() -> None:
    forward = Edge(30, 2, 8, 5)
    backward = Edge(2, 8, 2, 0)
    graph = Graph.from_records([8, 5, 2], [forward, backward])

    assert graph.vertices == {2, 5, 8}
    assert graph.incident_edges(5) == ()
    assert graph.edges == (forward, backward)
    assert graph.incident_edges(8) == (forward, backward)
    assert graph.add_vertex() == 9
    with pytest.raises(ValueError):
        graph.add_edge(2, 8, 7)

    graph.remove_edge(30)
    new_edge = graph.add_edge(2, 8, 7)
    assert new_edge.id == 31
    assert graph.incident_edges(2) == (backward, new_edge)


@pytest.mark.parametrize(
    "bad_id,error", [(0, ValueError), (-1, ValueError), (True, TypeError), (1.0, TypeError)]
)
def test_from_records_requires_positive_integer_ids(
    bad_id: object, error: type[Exception]
) -> None:
    with pytest.raises(error):
        Graph.from_records([bad_id], [])
    with pytest.raises(error):
        Graph.from_records([1, 2], [Edge(bad_id, 1, 2, 5)])


def test_from_records_rejects_duplicate_ids() -> None:
    with pytest.raises(ValueError):
        Graph.from_records([1, 2, 1], [])
    with pytest.raises(ValueError):
        Graph.from_records([1, 2], [Edge(4, 1, 2, 3), Edge(4, 2, 1, 5)])


@pytest.mark.parametrize(
    "invalid",
    [Edge(2, 1, 3, 5), Edge(2, 1, 1, 5), Edge(2, 1, 2, 7), Edge(2, 2, 1, -1)],
)
def test_from_records_checks_each_edge(invalid: Edge) -> None:
    with pytest.raises(ValueError):
        Graph.from_records([1, 2], [Edge(1, 1, 2, 5), invalid])


def test_add_vertex_assigns_an_id_and_stores_the_vertex() -> None:
    graph = Graph()

    assert graph.add_vertex() == 1
    assert graph.add_vertex() == 2
    assert graph.vertices == {1, 2}


def test_has_vertex_tracks_removal(graph: Graph) -> None:
    assert graph.has_vertex(1)
    graph.remove_vertex(1)
    assert not graph.has_vertex(1)


@pytest.mark.parametrize("vertex_id", [True, 1.0])
def test_has_vertex_rejects_non_integer_ids(graph: Graph, vertex_id: object) -> None:
    with pytest.raises(TypeError):
        graph.has_vertex(vertex_id)


def test_remove_vertex_deletes_only_its_incoming_and_outgoing_edges(graph: Graph) -> None:
    graph.add_vertex()
    graph.add_edge(1, 2, 5)
    graph.add_edge(2, 1, 7)
    remaining = graph.add_edge(1, 3, 4)
    graph.add_edge(2, 3, 0)

    graph.remove_vertex(2)

    assert graph.vertices == {1, 3}
    assert graph.edges == (remaining,)
    with pytest.raises(ValueError):
        graph.add_edge(1, 2, 5)


def test_remove_isolated_vertex_does_not_reuse_its_id(graph: Graph) -> None:
    graph.remove_vertex(2)

    assert graph.vertices == {1}
    assert graph.add_vertex() == 3


def test_incident_edges_follow_edits_at_both_ends(graph: Graph) -> None:
    graph.add_vertex()
    forward = graph.add_edge(1, 2, 5)
    backward = graph.add_edge(2, 1, 7)
    other = graph.add_edge(1, 3, 4)
    assert graph.incident_edges(1) == (forward, backward, other)
    assert graph.incident_edges(2) == (forward, backward)

    updated = graph.set_capacity(forward.id, 9)
    graph.remove_edge(backward.id)
    assert graph.incident_edges(1) == (updated, other)
    assert graph.incident_edges(2) == (updated,)

    graph.remove_vertex(2)
    assert graph.incident_edges(1) == (other,)
    graph.remove_vertex(1)
    assert graph.edges == ()
    assert graph.incident_edges(3) == ()


@pytest.mark.parametrize("vertex_id,error", [(3, KeyError), (True, TypeError), (1.0, TypeError)])
def test_invalid_vertex_removal_preserves_graph(
    graph: Graph, vertex_id: object, error: type[Exception]
) -> None:
    edge = graph.add_edge(1, 2, 5)
    with pytest.raises(error):
        graph.remove_vertex(vertex_id)

    assert graph.vertices == {1, 2}
    assert graph.edges == (edge,)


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


def test_set_capacity_updates_only_the_selected_edge(graph: Graph) -> None:
    forward = graph.add_edge(1, 2, 50)
    backward = graph.add_edge(2, 1, 7)
    snapshot = graph.edges

    updated = graph.set_capacity(forward.id, 0)

    assert (updated.id, updated.source, updated.target, updated.capacity) == (forward.id, 1, 2, 0)
    assert graph.edges == (updated, backward)
    assert snapshot[0].capacity == 50
    with pytest.raises(ValueError):
        graph.add_edge(1, 2, 5)


def test_remove_edge_frees_its_direction_and_retires_its_id(graph: Graph) -> None:
    forward = graph.add_edge(1, 2, 50)
    backward = graph.add_edge(2, 1, 7)

    graph.remove_edge(forward.id)
    assert graph.edges == (backward,)
    assert graph.vertices == {1, 2}

    new_edge = graph.add_edge(1, 2, 5)
    assert new_edge.id > backward.id
    with pytest.raises(KeyError):
        graph.remove_edge(forward.id)
    assert graph.edges == (backward, new_edge)


@pytest.mark.parametrize("capacity,error", [(-1, ValueError), (2.5, TypeError), (True, TypeError)])
def test_invalid_capacity_preserves_edge(
    graph: Graph, capacity: object, error: type[Exception]
) -> None:
    edge = graph.add_edge(1, 2, 5)
    with pytest.raises(error):
        graph.set_capacity(edge.id, capacity)
    assert graph.edges == (edge,)


@pytest.mark.parametrize("edge_id,error", [(99, KeyError), (True, TypeError), (1.0, TypeError)])
def test_edit_requires_existing_integer_edge_id(
    graph: Graph, edge_id: object, error: type[Exception]
) -> None:
    edge = graph.add_edge(1, 2, 5)
    with pytest.raises(error):
        graph.set_capacity(edge_id, 10)
    with pytest.raises(error):
        graph.remove_edge(edge_id)
    assert graph.edges == (edge,)
