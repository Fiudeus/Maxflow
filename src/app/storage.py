import json
from dataclasses import asdict
from math import isfinite
from pathlib import Path
from tempfile import TemporaryDirectory

from flow import Edge, Graph

from .document import GraphDocument

type Positions = dict[int, tuple[float, float]]


def save(
    path: Path,
    document: GraphDocument,
    positions: Positions | None = None,
) -> None:
    vertices = document.vertices
    data = {
        "vertices": sorted(vertices),
        "edges": [asdict(edge) for edge in document.edges],
        "source": document.source,
        "sink": document.sink,
    }

    if positions is not None:
        if positions.keys() != vertices:
            raise ValueError("Positions must match the graph vertices")
        layout = {}
        for vertex_id, (x, y) in positions.items():
            if type(vertex_id) is not int:
                raise ValueError("Vertex ID must be an integer")
            _validate_coordinates(x, y)
            layout[vertex_id] = {"x": x, "y": y}
        data["positions"] = layout

    result = document.result()
    data["result"] = asdict(result) if result is not None else None

    with TemporaryDirectory(dir=path.parent) as directory:
        temporary = Path(directory) / "graph.json"
        with temporary.open("w", encoding="utf-8") as file:
            json.dump(data, file, indent=2, allow_nan=False)
        temporary.replace(path)


def load(path: Path) -> tuple[GraphDocument, Positions | None]:
    """Read a graph and optional layout. Validate the report without resuming it."""
    with path.open(encoding="utf-8-sig") as file:
        data = json.load(file, object_pairs_hook=_unique_keys)

    if not isinstance(data, dict):
        raise ValueError("Expected a JSON object")
    vertices = data.get("vertices")
    edges = data.get("edges")
    if not isinstance(vertices, list) or not isinstance(edges, list):
        raise ValueError("Vertices and edges must be arrays")

    try:
        graph = Graph.from_records(vertices, (Edge(**record) for record in edges))
        document = GraphDocument(graph, source=data.get("source"), sink=data.get("sink"))
    except TypeError as error:
        raise ValueError("Invalid vertex, edge or terminal data") from error

    positions = None
    if "positions" in data:
        positions = _read_positions(data["positions"], document.vertices)
    if data.get("result") is not None:
        _validate_report(data["result"], document)
    return document, positions


def _unique_keys(pairs: list[tuple[str, object]]) -> dict[str, object]:
    data = dict(pairs)
    if len(data) != len(pairs):
        raise ValueError("Duplicate JSON key")
    return data


def _validate_coordinates(x: object, y: object) -> None:
    for value in (x, y):
        if type(value) not in (int, float):
            raise ValueError("Coordinates must be numbers")
        try:
            if not isfinite(value):
                raise ValueError("Coordinates must be finite")
        except OverflowError as error:
            raise ValueError("Coordinate is too large") from error


def _read_positions(data: object, vertices: frozenset[int]) -> Positions:
    if not isinstance(data, dict) or data.keys() != {str(v) for v in vertices}:
        raise ValueError("Positions must match the graph vertices")
    positions = {}
    for vertex_id in vertices:
        point = data[str(vertex_id)]
        if not isinstance(point, dict):
            raise ValueError("Expected a point for each vertex")
        x, y = point.get("x"), point.get("y")
        _validate_coordinates(x, y)
        positions[vertex_id] = (x, y)
    return positions


def _validate_report(report: object, document: GraphDocument) -> None:
    if document.source is None or document.sink is None:
        raise ValueError("A flow report requires both terminals")
    if not isinstance(report, dict) or type(report.get("finished")) is not bool:
        raise ValueError("Expected a flow report with a boolean finished flag")
    for key in ("total_flow", "step_count"):
        value = report.get(key)
        if type(value) is not int or value < 0:
            raise ValueError(f"{key} must be a non-negative integer")

    edges = document.edges
    flows = report.get("edge_flows")
    if not isinstance(flows, dict) or flows.keys() != {str(edge.id) for edge in edges}:
        raise ValueError("Reported flows must match the graph edges")

    balance = dict.fromkeys(document.vertices, 0)
    for edge in edges:
        flow = flows[str(edge.id)]
        if type(flow) is not int or not 0 <= flow <= edge.capacity:
            raise ValueError("Edge flow must be an integer within its capacity")
        balance[edge.source] -= flow
        balance[edge.target] += flow

    outflow = -balance.pop(document.source)
    inflow = balance.pop(document.sink)
    if outflow != report["total_flow"] or inflow != report["total_flow"]:
        raise ValueError("Terminal flows do not match the reported total")
    if any(balance.values()):
        raise ValueError("Flow is not conserved at an internal vertex")
