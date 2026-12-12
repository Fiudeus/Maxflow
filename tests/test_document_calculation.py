import pytest

from app.document import GraphDocument
from flow import FlowResult


@pytest.fixture
def document() -> GraphDocument:
    doc = GraphDocument()
    s, a, t = [doc.add_vertex() for _ in range(3)]
    doc.add_edge(s, t, 2)
    doc.add_edge(s, a, 3)
    doc.add_edge(a, t, 4)
    doc.set_source(s)
    doc.set_sink(t)
    return doc


def test_steps_share_progress_until_reset(document: GraphDocument) -> None:
    assert document.result() is None
    first = document.step()
    assert first is not None and first.total_flow == 2
    second = document.step()
    assert second is not None and second.total_flow == 5
    assert document.step() is None
    final = document.result()
    assert final is not None and final.finished
    assert document.run() == final

    document.reset()
    assert document.result() is None
    assert document.step() == first


def test_run_distinguishes_zero_maximum_from_missing_result() -> None:
    doc = GraphDocument()
    doc.set_source(doc.add_vertex())
    doc.set_sink(doc.add_vertex())
    assert doc.result() is None
    assert doc.run() == FlowResult(0, {}, 0, True)
    assert doc.result() == FlowResult(0, {}, 0, True)


@pytest.mark.parametrize("missing", ["source", "sink"])
def test_calculation_requires_both_terminals(missing: str) -> None:
    doc = GraphDocument()
    vertex = doc.add_vertex()
    if missing == "source":
        doc.set_sink(vertex)
    else:
        doc.set_source(vertex)

    for start in (doc.step, doc.run):
        with pytest.raises(ValueError):
            start()
        assert doc.result() is None


@pytest.mark.parametrize("role", ["source", "sink"])
def test_clearing_terminal_discards_progress(
    document: GraphDocument, role: str
) -> None:
    direct = document.edges[0]
    document.step()
    if role == "source":
        document.set_source(None)
        assert document.source is None and document.sink == direct.target
    else:
        document.set_sink(None)
        assert document.sink is None and document.source == direct.source

    assert document.result() is None
    with pytest.raises(ValueError):
        document.run()


def test_failed_and_redundant_edits_preserve_progress(document: GraphDocument) -> None:
    direct = document.edges[0]
    document.step()
    before = document.result()
    assert before is not None and not before.finished

    with pytest.raises(ValueError):
        document.set_capacity(direct.id, -1)
    with pytest.raises(ValueError):
        document.set_source(direct.target)
    with pytest.raises(KeyError):
        document.remove_edge(99)
    document.set_capacity(direct.id, direct.capacity)
    document.set_source(direct.source)
    document.set_sink(direct.target)

    assert document.result() == before
    final = document.run()
    assert final.finished and final.total_flow == 5 and final.step_count == 2


def test_new_capacity_restarts_from_zero(document: GraphDocument) -> None:
    direct = document.edges[0]
    document.step()
    document.set_capacity(direct.id, 1)

    assert document.result() is None
    first = document.step()
    assert first is not None and first.total_flow == 1
    assert document.run().total_flow == 4


@pytest.mark.parametrize("finished", [False, True])
@pytest.mark.parametrize(
    "edit,expected_flow",
    [
        ("add_vertex", 5),
        ("remove_vertex", 2),
        ("add_edge", 5),
        ("remove_edge", 3),
        ("source", 4),
        ("sink", 3),
    ],
)
def test_edit_discards_calculation(
    document: GraphDocument, edit: str, expected_flow: int, finished: bool
) -> None:
    direct, via, _ = document.edges
    if finished:
        document.run()
    else:
        document.step()

    if edit == "add_vertex":
        document.add_vertex()
    elif edit == "remove_vertex":
        document.remove_vertex(via.target)
    elif edit == "add_edge":
        document.add_edge(direct.target, direct.source, 1)
    elif edit == "remove_edge":
        document.remove_edge(direct.id)
    elif edit == "source":
        document.set_source(via.target)
    elif edit == "sink":
        document.set_sink(via.target)

    assert document.result() is None
    assert document.run().total_flow == expected_flow
