from .network import Graph


class FlowState:
    """Flow on each edge for one calculation, initially zero."""

    def __init__(self, graph: Graph) -> None:
        self._capacity: dict[int, int] = {}
        self._flow: dict[int, int] = {}
        for edge in graph.edges:
            self._capacity[edge.id] = edge.capacity
            self._flow[edge.id] = 0

    def flow_on(self, edge_id: int) -> int:
        return self._flow[edge_id]

    def remaining_capacity(self, edge_id: int) -> int:
        return self._capacity[edge_id] - self._flow[edge_id]
