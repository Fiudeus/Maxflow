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
        if type(edge_id) is not int:
            raise TypeError("Edge ID must be an integer")
        return self._flow[edge_id]

    def copy_flows(self) -> dict[int, int]:
        return self._flow.copy()

    def remaining_capacity(self, edge_id: int) -> int:
        current_flow = self.flow_on(edge_id)
        return self._capacity[edge_id] - current_flow

    def add_flow(self, edge_id: int, amount: int) -> None:
        self._validate_amount(amount)
        if amount > self.remaining_capacity(edge_id):
            raise ValueError("Flow amount exceeds remaining capacity")

        self._flow[edge_id] += amount

    def cancel_flow(self, edge_id: int, amount: int) -> None:
        self._validate_amount(amount)
        if amount > self.flow_on(edge_id):
            raise ValueError("Cannot cancel more than the current flow")

        self._flow[edge_id] -= amount

    @staticmethod
    def _validate_amount(amount: int) -> None:
        if type(amount) is not int:
            raise TypeError("Flow amount must be an integer")
        if amount <= 0:
            raise ValueError("Flow amount must be positive")
