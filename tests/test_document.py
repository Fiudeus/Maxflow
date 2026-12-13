import pytest

from app.document import GraphDocument
from flow import Edge, Graph


def test_restored_document_starts_fresh_and_follows_edge_order() -> None:
    edges = [Edge(9, 2, 5, 3), Edge(1, 2, 8, 4), Edge(7, 5, 8, 3)]
    document = GraphDocument(Graph.from_records([2, 5, 8], edges), source=2, sink=8)

    assert document.result() is None
    step = document.step()
    assert step is not None
    assert [arc.edge_id for arc in step.path] == [9, 7]
    assert document.run().total_flow == 7
    document.remove_vertex(5)
    assert document.result() is None
    assert document.edges == (edges[1],)


@pytest.mark.parametrize("source,sink", [(None, None), (2, None), (None, 5)])
def test_restored_document_allows_unassigned_terminals(
    source: int | None, sink: int | None
) -> None:
    document = GraphDocument(Graph.from_records([2, 5], []), source=source, sink=sink)
    assert (document.source, document.sink) == (source, sink)


@pytest.mark.parametrize("source,sink", [(2, 2), (3, 5), (2, 3)])
def test_restored_document_checks_terminals(source: int, sink: int) -> None:
    with pytest.raises(ValueError):
        GraphDocument(Graph.from_records([2, 5], []), source=source, sink=sink)


def test_new_document_has_its_own_empty_graph_and_no_terminals() -> None:
    first = GraphDocument()
    first.set_source(first.add_vertex())

    second = GraphDocument()
    assert second.vertices == set()
    assert second.edges == ()
    assert second.source is None
    assert second.sink is None


def test_counts_follow_vertex_removal_with_incident_edges() -> None:
    document = GraphDocument()
    a, b, c = [document.add_vertex() for _ in range(3)]
    document.add_edge(a, b, 5)
    document.add_edge(b, c, 4)
    document.add_edge(a, c, 3)
    assert document.vertex_count == 3
    assert document.edge_count == 3

    document.remove_vertex(b)

    assert document.vertex_count == 2
    assert document.edge_count == 1


def test_terminals_can_be_selected_and_changed_independently() -> None:
    document = GraphDocument()
    a, b, c = [document.add_vertex() for _ in range(3)]
    assert document.vertices == {a, b, c}

    document.set_sink(b)
    assert document.source is None
    assert document.sink == b

    document.set_source(a)
    document.set_sink(c)
    document.set_source(b)
    assert document.source == b
    assert document.sink == c


@pytest.mark.parametrize(
    "vertex_id,error", [(3, ValueError), (True, TypeError), (1.0, TypeError)]
)
def test_invalid_vertex_preserves_both_terminals(
    vertex_id: object, error: type[Exception]
) -> None:
    document = GraphDocument()
    a, b = document.add_vertex(), document.add_vertex()
    document.set_source(a)
    document.set_sink(b)

    for select in (document.set_source, document.set_sink):
        with pytest.raises(error):
            select(vertex_id)
        assert document.source == a
        assert document.sink == b


def test_swapping_terminals_preserves_the_directed_edge() -> None:
    document = GraphDocument()
    a, b = document.add_vertex(), document.add_vertex()
    edge = document.add_edge(a, b, 5)
    document.set_source(a)
    document.set_sink(b)

    document.set_source(None)
    document.set_sink(a)
    document.set_source(b)

    assert document.source == b
    assert document.sink == a
    assert document.edges == (edge,)


def test_both_terminals_can_remain_unassigned() -> None:
    document = GraphDocument()
    document.set_source(document.add_vertex())
    document.set_sink(document.add_vertex())

    document.set_source(None)
    document.set_sink(None)
    document.set_sink(None)

    assert document.source is None
    assert document.sink is None


def test_same_vertex_cannot_be_both_source_and_sink() -> None:
    document = GraphDocument()
    a, b = document.add_vertex(), document.add_vertex()
    document.set_source(a)
    document.set_sink(b)

    with pytest.raises(ValueError):
        document.set_source(b)
    with pytest.raises(ValueError):
        document.set_sink(a)
    assert document.source == a
    assert document.sink == b


@pytest.mark.parametrize(
    "removed,expected_source,expected_sink",
    [(1, None, 2), (2, 1, None), (3, 1, 2)],
)
def test_removing_vertex_clears_only_its_role(
    removed: int, expected_source: int | None, expected_sink: int | None
) -> None:
    document = GraphDocument()
    a, b, c = [document.add_vertex() for _ in range(3)]
    document.set_source(a)
    document.set_sink(b)

    document.remove_vertex(removed)

    assert document.vertices == {a, b, c} - {removed}
    assert document.source == expected_source
    assert document.sink == expected_sink


@pytest.mark.parametrize(
    "vertex_id,error", [(3, KeyError), (True, TypeError), (2.0, TypeError)]
)
def test_failed_removal_preserves_vertices_and_terminals(
    vertex_id: object, error: type[Exception]
) -> None:
    document = GraphDocument()
    a, b = document.add_vertex(), document.add_vertex()
    document.set_source(a)
    document.set_sink(b)

    with pytest.raises(error):
        document.remove_vertex(vertex_id)

    assert document.vertices == {a, b}
    assert document.source == a
    assert document.sink == b


def test_editing_one_direction_preserves_opposite_edge_and_terminals() -> None:
    document = GraphDocument()
    a, b = document.add_vertex(), document.add_vertex()
    document.set_source(a)
    document.set_sink(b)
    forward = document.add_edge(a, b, 5)
    backward = document.add_edge(b, a, 7)
    assert document.edges == (Edge(forward.id, a, b, 5), Edge(backward.id, b, a, 7))

    updated = document.set_capacity(forward.id, 0)
    assert updated == Edge(forward.id, a, b, 0)
    assert document.edges == (updated, backward)

    document.remove_edge(forward.id)
    assert document.edges == (backward,)
    assert document.vertices == {a, b}
    assert document.source == a
    assert document.sink == b


def test_invalid_edge_edits_preserve_document() -> None:
    document = GraphDocument()
    a, b = document.add_vertex(), document.add_vertex()
    document.set_source(a)
    document.set_sink(b)
    edge = document.add_edge(a, b, 5)

    with pytest.raises(ValueError):
        document.add_edge(a, b, 10)
    with pytest.raises(ValueError):
        document.set_capacity(edge.id, -1)
    with pytest.raises(KeyError):
        document.remove_edge(99)

    assert document.edges == (edge,)
    assert document.vertices == {a, b}
    assert document.source == a
    assert document.sink == b
