import pytest

from flow import Graph
from flow.state import FlowState


def test_initial_flow_and_remaining_capacity_for_each_edge() -> None:
    graph = Graph()
    a = graph.add_vertex()
    b = graph.add_vertex()
    forward = graph.add_edge(a, b, 5)
    backward = graph.add_edge(b, a, 0)

    state = FlowState(graph)

    assert state.flow_on(forward.id) == 0
    assert state.remaining_capacity(forward.id) == 5
    assert state.flow_on(backward.id) == 0
    assert state.remaining_capacity(backward.id) == 0


@pytest.fixture
def state() -> FlowState:
    graph = Graph()
    a = graph.add_vertex()
    b = graph.add_vertex()
    graph.add_edge(a, b, 5)
    graph.add_edge(b, a, 2)
    return FlowState(graph)


def test_add_flow_accumulates_on_the_selected_edge(state: FlowState) -> None:
    state.add_flow(1, 3)
    state.add_flow(1, 2)

    assert state.flow_on(1) == 5
    assert state.remaining_capacity(1) == 0
    assert state.flow_on(2) == 0


@pytest.mark.parametrize(
    "amount,error",
    [(3, ValueError), (0, ValueError), (-1, ValueError), (1.5, TypeError), (True, TypeError)],
)
def test_invalid_addition_preserves_flow(
    state: FlowState, amount: object, error: type[Exception]
) -> None:
    state.add_flow(1, 3)

    with pytest.raises(error):
        state.add_flow(1, amount)

    assert state.flow_on(1) == 3


@pytest.mark.parametrize("edge_id,error", [(3, KeyError), (True, TypeError), (1.0, TypeError)])
def test_flow_operations_require_a_known_integer_edge_id(
    state: FlowState, edge_id: object, error: type[Exception]
) -> None:
    state.add_flow(1, 3)

    with pytest.raises(error):
        state.flow_on(edge_id)
    with pytest.raises(error):
        state.remaining_capacity(edge_id)
    with pytest.raises(error):
        state.add_flow(edge_id, 1)
    with pytest.raises(error):
        state.cancel_flow(edge_id, 1)

    assert state.flow_on(1) == 3
    assert state.remaining_capacity(1) == 2


def test_cancel_flow_frees_capacity_on_the_selected_edge(state: FlowState) -> None:
    state.add_flow(1, 3)
    state.add_flow(2, 2)

    state.cancel_flow(1, 2)

    assert state.flow_on(1) == 1
    assert state.remaining_capacity(1) == 4
    assert state.flow_on(2) == 2

    state.cancel_flow(1, 1)
    assert state.flow_on(1) == 0


def test_cancel_flow_rejects_more_than_current_flow(state: FlowState) -> None:
    state.add_flow(1, 3)
    state.cancel_flow(1, 2)

    with pytest.raises(ValueError):
        state.cancel_flow(1, 2)

    assert state.flow_on(1) == 1
