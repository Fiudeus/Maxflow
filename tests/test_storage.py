import json
from pathlib import Path

import pytest

from app.document import GraphDocument
from app.storage import save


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
