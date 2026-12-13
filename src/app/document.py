from flow import Edge, FlowResult, FlowStep, FordFulkerson, Graph


class GraphDocument:
    def __init__(
        self, graph: Graph | None = None, *, source: int | None = None, sink: int | None = None
    ) -> None:
        """Take ownership of the supplied graph. Edit it through this document."""
        self._graph = Graph() if graph is None else graph
        self._source: int | None = None
        self._sink: int | None = None
        self._solver: FordFulkerson | None = None
        self.set_source(source)
        self.set_sink(sink)

    @property
    def vertex_count(self) -> int:
        return self._graph.vertex_count

    @property
    def edge_count(self) -> int:
        return self._graph.edge_count

    @property
    def vertices(self) -> frozenset[int]:
        return self._graph.vertices

    @property
    def edges(self) -> tuple[Edge, ...]:
        return self._graph.edges

    @property
    def source(self) -> int | None:
        return self._source

    @property
    def sink(self) -> int | None:
        return self._sink

    def add_vertex(self) -> int:
        vertex_id = self._graph.add_vertex()
        self.reset()
        return vertex_id

    def remove_vertex(self, vertex_id: int) -> None:
        self._graph.remove_vertex(vertex_id)
        if vertex_id == self._source:
            self._source = None
        elif vertex_id == self._sink:
            self._sink = None
        self.reset()

    def add_edge(self, source: int, target: int, capacity: int) -> Edge:
        edge = self._graph.add_edge(source, target, capacity)
        self.reset()
        return edge

    def set_capacity(self, edge_id: int, capacity: int) -> Edge:
        revision = self._graph.revision
        edge = self._graph.set_capacity(edge_id, capacity)
        if self._graph.revision != revision:
            self.reset()
        return edge

    def remove_edge(self, edge_id: int) -> None:
        self._graph.remove_edge(edge_id)
        self.reset()

    def set_source(self, vertex_id: int | None) -> None:
        self._validate_terminal(vertex_id, self._sink)
        if vertex_id != self._source:
            self._source = vertex_id
            self.reset()

    def set_sink(self, vertex_id: int | None) -> None:
        self._validate_terminal(vertex_id, self._source)
        if vertex_id != self._sink:
            self._sink = vertex_id
            self.reset()

    def _validate_terminal(self, vertex_id: int | None, other: int | None) -> None:
        if vertex_id is None:
            return
        if not self._graph.has_vertex(vertex_id):
            raise ValueError("Vertex must exist in the graph")
        if vertex_id == other:
            raise ValueError("Source and sink must be distinct")

    def step(self) -> FlowStep | None:
        return self._get_solver().step()

    def run(self) -> FlowResult:
        return self._get_solver().run()

    def result(self) -> FlowResult | None:
        if self._solver is None:
            return None
        return self._solver.result()

    def reset(self) -> None:
        self._solver = None

    def _get_solver(self) -> FordFulkerson:
        if self._solver is None:
            if self._source is None or self._sink is None:
                raise ValueError("Select both source and sink before starting")
            self._solver = FordFulkerson(self._graph, self._source, self._sink)
        return self._solver
