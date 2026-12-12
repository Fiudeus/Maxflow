from flow import Graph


class GraphDocument:
    def __init__(self) -> None:
        self._graph = Graph()
        self._source: int | None = None
        self._sink: int | None = None

    @property
    def vertices(self) -> frozenset[int]:
        return self._graph.vertices

    @property
    def source(self) -> int | None:
        return self._source

    @property
    def sink(self) -> int | None:
        return self._sink

    def add_vertex(self) -> int:
        return self._graph.add_vertex()

    def remove_vertex(self, vertex_id: int) -> None:
        self._graph.remove_vertex(vertex_id)
        if vertex_id == self._source:
            self._source = None
        elif vertex_id == self._sink:
            self._sink = None

    def set_source(self, vertex_id: int) -> None:
        self._validate_terminal(vertex_id, self._sink)
        self._source = vertex_id

    def set_sink(self, vertex_id: int) -> None:
        self._validate_terminal(vertex_id, self._source)
        self._sink = vertex_id

    def _validate_terminal(self, vertex_id: int, other: int | None) -> None:
        if not self._graph.has_vertex(vertex_id):
            raise ValueError("Vertex must exist in the graph")
        if vertex_id == other:
            raise ValueError("Source and sink must be distinct")
