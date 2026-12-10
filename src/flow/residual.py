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
        self.state = FlowState(graph)
        self._incident: dict[int, list[Edge]] = {vertex: [] for vertex in graph.vertices}
        for edge in graph.edges:
            self._incident[edge.source].append(edge)
            self._incident[edge.target].append(edge)

    def available_from(self, vertex: int) -> list[ResidualArc]:
        """Return the currently usable residual arcs leaving this vertex."""
        if type(vertex) is not int:
            raise TypeError("Vertex ID must be an integer")

        arcs = []
        for edge in self._incident[vertex]:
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
