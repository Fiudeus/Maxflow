import pytest

from app.document import GraphDocument


def test_new_document_has_its_own_empty_graph_and_no_terminals() -> None:
    first = GraphDocument()
    first.set_source(first.add_vertex())

    second = GraphDocument()
    assert second.vertices == set()
    assert second.source is None
    assert second.sink is None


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
