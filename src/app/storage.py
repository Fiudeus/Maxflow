import json
from dataclasses import asdict
from pathlib import Path
from tempfile import TemporaryDirectory

from .document import GraphDocument


def save(
    path: Path,
    document: GraphDocument,
    positions: dict[int, tuple[float, float]] | None = None,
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
            if type(x) not in (int, float) or type(y) not in (int, float):
                raise ValueError("Coordinates must be numbers")
            layout[vertex_id] = {"x": x, "y": y}
        data["positions"] = layout

    result = document.result()
    data["result"] = asdict(result) if result is not None else None

    with TemporaryDirectory(dir=path.parent) as directory:
        temporary = Path(directory) / "graph.json"
        with temporary.open("w", encoding="utf-8") as file:
            json.dump(data, file, indent=2, allow_nan=False)
        temporary.replace(path)
