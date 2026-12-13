import json
from pathlib import Path

import pytest

from app.document import GraphDocument
from app.storage import load, save
from flow import Edge, Graph


def test_save_preserves_ids_isolated_vertices_and_edge_order(tmp_path: Path) -> None:
    doc = GraphDocument()
    a, b, c, isolated = [doc.add_vertex() for _ in range(4)]
    doc.add_edge(a, b, 5)
    doc.add_edge(c, a, 0)
    doc.add_edge(a, c, 7)
    doc.remove_vertex(b)
    doc.set_source(a)
    path = tmp_path / "граф.json"

    save(path, doc)

    assert json.loads(path.read_text(encoding="utf-8")) == {
        "vertices": [a, c, isolated],
        "edges": [
            {"id": 2, "source": c, "target": a, "capacity": 0},
            {"id": 3, "source": a, "target": c, "capacity": 7},
        ],
        "source": a,
        "sink": None,
        "result": None,
    }


def test_save_positions_and_calculation_progress(tmp_path: Path) -> None:
    doc = GraphDocument()
    s, a, b, t = [doc.add_vertex() for _ in range(4)]
    for source, target in [(s, a), (a, b), (b, t), (s, b), (a, t)]:
        doc.add_edge(source, target, 1)
    doc.set_source(s)
    doc.set_sink(t)
    positions = {s: (-10.5, 0), a: (20, -5), b: (20, 15.25), t: (50, 0)}
    path = tmp_path / "graph.json"

    doc.step()
    before = doc.result()
    save(path, doc, positions)
    assert doc.result() == before
    data = json.loads(path.read_text(encoding="utf-8"))
    assert data["positions"] == {
        "1": {"x": -10.5, "y": 0},
        "2": {"x": 20, "y": -5},
        "3": {"x": 20, "y": 15.25},
        "4": {"x": 50, "y": 0},
    }
    assert data["result"] == {
        "total_flow": 1,
        "step_count": 1,
        "finished": False,
        "edge_flows": {"1": 1, "2": 1, "3": 1, "4": 0, "5": 0},
    }

    doc.run()
    save(path, doc, positions)
    assert json.loads(path.read_text(encoding="utf-8"))["result"] == {
        "total_flow": 2,
        "step_count": 2,
        "finished": True,
        "edge_flows": {"1": 1, "2": 0, "3": 1, "4": 1, "5": 1},
    }

    doc.reset()
    save(path, doc)
    assert json.loads(path.read_text(encoding="utf-8"))["result"] is None


def test_save_zero_maximum_is_distinct_from_no_result(tmp_path: Path) -> None:
    doc = GraphDocument()
    doc.set_source(doc.add_vertex())
    doc.set_sink(doc.add_vertex())
    doc.run()
    path = tmp_path / "zero.json"

    save(path, doc)

    data = json.loads(path.read_text(encoding="utf-8"))
    assert data["source"] == 1 and data["sink"] == 2
    assert data["result"] == {
        "total_flow": 0,
        "step_count": 0,
        "finished": True,
        "edge_flows": {},
    }


@pytest.mark.parametrize(
    "positions",
    [
        {},
        {1: (0, 0), 2: (1, 1)},
        {True: (0, 0)},
        {1: (False, 0)},
        {1: (float("nan"), 0)},
        {1: (0, float("inf"))},
    ],
)
def test_invalid_positions_leave_existing_file_intact(
    tmp_path: Path, positions: dict[int, tuple[float, float]]
) -> None:
    doc = GraphDocument()
    doc.add_vertex()
    path = tmp_path / "graph.json"
    path.write_text("original", encoding="utf-8")

    with pytest.raises(ValueError):
        save(path, doc, positions)

    assert path.read_text(encoding="utf-8") == "original"


@pytest.mark.parametrize("stage", ["new", "step", "finished"])
def test_round_trip_preserves_graph_and_layout_but_starts_fresh(
    tmp_path: Path, stage: str
) -> None:
    edges = [Edge(9, 2, 5, 3), Edge(1, 2, 8, 4), Edge(7, 5, 8, 3)]
    doc = GraphDocument(Graph.from_records([2, 5, 8, 10], edges), source=2, sink=8)
    if stage == "step":
        doc.step()
    elif stage == "finished":
        doc.run()
    positions = {2: (-1.5, 0), 5: (4, 2.5), 8: (8, -3), 10: (20, 2)}
    path = tmp_path / "граф.json"
    save(path, doc, positions)

    restored, layout = load(path)

    assert restored.vertices == doc.vertices
    assert restored.edges == doc.edges
    assert (restored.source, restored.sink) == (2, 8)
    assert layout == positions
    assert restored.result() is None
    step = restored.step()
    assert step is not None and step.total_flow == 3


@pytest.mark.parametrize("encoding", ["utf-8", "utf-8-sig"])
def test_load_without_layout_or_report(tmp_path: Path, encoding: str) -> None:
    path = tmp_path / "graph.json"
    path.write_text('{"vertices": [8], "edges": [], "sink": 8}', encoding=encoding)
    doc, positions = load(path)
    assert doc.vertices == {8}
    assert doc.source is None and doc.sink == 8
    assert doc.result() is None and positions is None


@pytest.fixture
def graph_data() -> dict:
    return {
        "vertices": [1, 2, 3],
        "edges": [
            {"id": 5, "source": 1, "target": 2, "capacity": 4},
            {"id": 6, "source": 2, "target": 3, "capacity": 4},
        ],
        "source": 1,
        "sink": 3,
    }


def write_graph(tmp_path: Path, data: dict) -> Path:
    path = tmp_path / "graph.json"
    path.write_text(json.dumps(data), encoding="utf-8")
    return path


@pytest.mark.parametrize(
    "text",
    [
        "{",
        "[]",
        "{}",
        '{"vertices": [], "edges": {}}',
        '{"vertices": [], "vertices": [1], "edges": []}',
        '{"vertices": [1, 1], "edges": []}',
        '{"vertices": [1], "edges": [{"id": 1}]}',
    ],
)
def test_load_rejects_malformed_files(tmp_path: Path, text: str) -> None:
    path = tmp_path / "graph.json"
    path.write_text(text, encoding="utf-8")
    with pytest.raises(ValueError):
        load(path)


@pytest.mark.parametrize("change", [{"id": 5}, {"target": 9}, {"capacity": True}])
def test_load_rejects_invalid_last_edge(tmp_path: Path, graph_data: dict, change: dict) -> None:
    graph_data["edges"][-1].update(change)
    with pytest.raises(ValueError):
        load(write_graph(tmp_path, graph_data))


@pytest.mark.parametrize("source", [3, 99, True])
def test_load_checks_terminals(tmp_path: Path, graph_data: dict, source: object) -> None:
    graph_data["source"] = source
    with pytest.raises(ValueError):
        load(write_graph(tmp_path, graph_data))


@pytest.mark.parametrize(
    "positions",
    [
        None,
        {},
        {"1": {"x": 1, "y": 2}, "2": {"x": 3, "y": 4}},
        {"1": {"x": 0}},
        {"1": {"x": True, "y": 0}},
        {"1": {"x": 0, "y": float("inf")}},
        {"1": {"x": float("nan"), "y": 1}},
        {"1": {"x": 10**400, "y": 0}},
    ],
)
def test_load_requires_complete_finite_positions(tmp_path: Path, positions: object) -> None:
    data = {"vertices": [1], "edges": [], "positions": positions}
    with pytest.raises(ValueError):
        load(write_graph(tmp_path, data))


@pytest.mark.parametrize(
    "change",
    [
        {"total_flow": 2},
        {"total_flow": True},
        {"step_count": -1},
        {"finished": 1},
        {"edge_flows": {"5": 3}},
        {"edge_flows": {"5": 3, "6": 3, "7": 0}},
        {"edge_flows": {"5": 3.0, "6": 3}},
        {"edge_flows": {"5": 3, "6": 2}},
        {"edge_flows": {"5": 5, "6": 5}, "total_flow": 5},
    ],
)
def test_load_checks_report(tmp_path: Path, graph_data: dict, change: dict) -> None:
    graph_data["result"] = {
        "total_flow": 3,
        "step_count": 1,
        "finished": False,
        "edge_flows": {"5": 3, "6": 3},
        **change,
    }
    with pytest.raises(ValueError):
        load(write_graph(tmp_path, graph_data))


def test_load_rejects_unbalanced_internal_vertices_with_correct_total(
    tmp_path: Path, graph_data: dict
) -> None:
    graph_data["vertices"].append(4)
    graph_data["edges"][1]["source"] = 4
    graph_data["result"] = {
        "total_flow": 3,
        "step_count": 1,
        "finished": False,
        "edge_flows": {"5": 3, "6": 3},
    }
    with pytest.raises(ValueError):
        load(write_graph(tmp_path, graph_data))


def test_report_requires_both_terminals_even_for_zero_flow(tmp_path: Path) -> None:
    doc = GraphDocument(Graph.from_records([1, 2], []), source=1, sink=2)
    doc.run()
    path = tmp_path / "zero.json"
    save(path, doc)
    restored, _ = load(path)
    assert restored.result() is None
    data = json.loads(path.read_text(encoding="utf-8"))
    data["sink"] = None
    with pytest.raises(ValueError):
        load(write_graph(tmp_path, data))
