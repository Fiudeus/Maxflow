from dataclasses import dataclass

from .residual import ResidualArc


@dataclass(frozen=True)
class FlowResult:
    """Snapshot of the flow after zero or more augmentations."""

    total_flow: int
    edge_flows: dict[int, int]
    step_count: int
    finished: bool


@dataclass(frozen=True)
class FlowStep:
    """One augmentation, with residual capacities as they were before the step."""

    path: tuple[ResidualArc, ...]
    amount: int
    total_flow: int

    @property
    def changes(self) -> dict[int, int]:
        """Signed flow change for each original edge on the path."""
        return {
            arc.edge_id: self.amount if arc.is_forward else -self.amount
            for arc in self.path
        }
