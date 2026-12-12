from collections.abc import Iterator
from dataclasses import dataclass

from .network import Edge, Graph
from .state import FlowState


@dataclass(frozen=True)
class ResidualArc:
    target: int
    edge_id: int
    is_forward: bool
    capacity: int


class ResidualNetwork:
    def __init__(self, graph: Graph) -> None:
        self._graph = graph
        self._revision = graph.revision
        self.state = FlowState(graph)

    def check_revision(self) -> None:
        if self._graph.revision != self._revision:
            raise RuntimeError("Graph changed during calculation. Start a new calculation.")

    def available_from(self, vertex: int) -> Iterator[ResidualArc]:
        """Consume this iterator within one search, before changing the flow."""
        self.check_revision()
        return self._iter_arcs(vertex, self._graph.incident_edges(vertex))

    def _iter_arcs(self, vertex: int, edges: tuple[Edge, ...]) -> Iterator[ResidualArc]:
        for edge in edges:
            is_forward = edge.source == vertex
            if is_forward:
                target = edge.target
                capacity = self.state.remaining_capacity(edge.id)
            else:
                target = edge.source
                capacity = self.state.flow_on(edge.id)

            if capacity > 0:
                yield ResidualArc(target, edge.id, is_forward, capacity)
