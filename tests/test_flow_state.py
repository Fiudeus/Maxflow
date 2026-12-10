from flow import FlowState, Graph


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
