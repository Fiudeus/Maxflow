from dataclasses import dataclass

from .network import Graph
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

    def available_from(self, vertex: int) -> list[ResidualArc]:
        """Return the currently usable residual arcs leaving this vertex."""
        self.check_revision()
        arcs = []
        for edge in self._graph.incident_edges(vertex):
            is_forward = edge.source == vertex
            if is_forward:
                target = edge.target
                capacity = self.state.remaining_capacity(edge.id)
            else:
                target = edge.source
                capacity = self.state.flow_on(edge.id)

            if capacity > 0:
                arcs.append(ResidualArc(target, edge.id, is_forward, capacity))
        return arcs
