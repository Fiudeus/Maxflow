from .network import Graph
from .residual import ResidualArc, ResidualNetwork
from .results import FlowResult, FlowStep


class FordFulkerson:
    """Editing the graph invalidates this solver. Further calls raise RuntimeError."""

    def __init__(self, graph: Graph, source: int, sink: int) -> None:
        if type(source) is not int or type(sink) is not int:
            raise TypeError("Source and sink IDs must be integers")
        vertices = graph.vertices
        if source not in vertices or sink not in vertices:
            raise ValueError("Source and sink must exist in the graph")
        if source == sink:
            raise ValueError("Source and sink must be distinct")

        self._source = source
        self._sink = sink
        self._network = ResidualNetwork(graph)
        self._total_flow = 0
        self._step_count = 0
        self._finished = False

    @property
    def finished(self) -> bool:
        self._network.check_revision()
        return self._finished

    def step(self) -> FlowStep | None:
        """Augment one path or mark the calculation finished if none exists."""
        if self.finished:
            return None

        path = _find_path(self._network, self._source, self._sink)
        if path is None:
            self._finished = True
            return None

        amount = min(arc.capacity for arc in path)
        state = self._network.state
        for arc in path:
            if arc.is_forward:
                state.add_flow(arc.edge_id, amount)
            else:
                state.cancel_flow(arc.edge_id, amount)

        self._total_flow += amount
        self._step_count += 1
        return FlowStep(tuple(path), amount, self._total_flow)

    def result(self) -> FlowResult:
        """Read the current result without advancing the calculation."""
        self._network.check_revision()
        return FlowResult(
            total_flow=self._total_flow,
            edge_flows=self._network.state.copy_flows(),
            step_count=self._step_count,
            finished=self._finished,
        )

    def run(self) -> FlowResult:
        """Continue from the current flow until the maximum is confirmed."""
        while not self.finished:
            self.step()
        return self.result()


def _find_path(
    network: ResidualNetwork, source: int, sink: int
) -> list[ResidualArc] | None:
    """Find a residual path between distinct terminals in depth-first order."""
    visited = {source}
    path: list[ResidualArc] = []
    stack = [iter(network.available_from(source))]

    while stack:
        arc = next(stack[-1], None)
        if arc is None:
            stack.pop()
            if path:
                path.pop()
            continue

        if arc.target in visited:
            continue
        visited.add(arc.target)
        path.append(arc)
        if arc.target == sink:
            return path
        stack.append(iter(network.available_from(arc.target)))

    return None
