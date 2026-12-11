import pytest

from flow import FlowResult, FordFulkerson, Graph
from flow.ford_fulkerson import _find_path
from flow.residual import ResidualArc, ResidualNetwork


def test_search_skips_a_dead_end_and_returns_arcs_in_path_order() -> None:
    graph = Graph()
    source, dead_end, middle, sink = [graph.add_vertex() for _ in range(4)]
    graph.add_edge(source, dead_end, 1)
    graph.add_edge(dead_end, source, 1)
    first = graph.add_edge(source, middle, 5)
    last = graph.add_edge(middle, sink, 3)
    network = ResidualNetwork(graph)

    assert _find_path(network, source, sink) == [
        ResidualArc(middle, first.id, True, 5),
        ResidualArc(sink, last.id, True, 3),
    ]

    network.state.add_flow(last.id, 3)
    assert _find_path(network, source, sink) is None


def test_depth_first_search_can_use_a_reverse_arc_without_changing_flow() -> None:
    graph = Graph()
    source, a, b, sink = [graph.add_vertex() for _ in range(4)]
    sa = graph.add_edge(source, a, 1)
    ab = graph.add_edge(a, b, 1)
    bt = graph.add_edge(b, sink, 1)
    sb = graph.add_edge(source, b, 1)
    at = graph.add_edge(a, sink, 1)
    network = ResidualNetwork(graph)

    assert _find_path(network, source, sink) == [
        ResidualArc(a, sa.id, True, 1),
        ResidualArc(b, ab.id, True, 1),
        ResidualArc(sink, bt.id, True, 1),
    ]
    for edge in (sa, ab, bt):
        network.state.add_flow(edge.id, 1)

    assert _find_path(network, source, sink) == [
        ResidualArc(b, sb.id, True, 1),
        ResidualArc(a, ab.id, False, 1),
        ResidualArc(sink, at.id, True, 1),
    ]
    assert [network.state.flow_on(edge.id) for edge in graph.edges] == [1, 1, 1, 0, 0]


def test_step_adds_the_bottleneck_once_for_the_whole_path() -> None:
    graph = Graph()
    s, a, t = [graph.add_vertex() for _ in range(3)]
    sa = graph.add_edge(s, a, 5)
    at = graph.add_edge(a, t, 3)
    solver = FordFulkerson(graph, s, t)

    step = solver.step()
    assert step is not None
    assert step.path == (ResidualArc(a, sa.id, True, 5), ResidualArc(t, at.id, True, 3))
    assert step.amount == step.total_flow == 3
    assert step.changes == {sa.id: 3, at.id: 3}
    assert solver.step() is None
    assert solver.finished
    assert solver.step() is None


def test_second_step_cancels_the_bridge_and_increases_total_flow() -> None:
    graph = Graph()
    s, a, b, t = [graph.add_vertex() for _ in range(4)]
    sa = graph.add_edge(s, a, 1)
    ab = graph.add_edge(a, b, 1)
    bt = graph.add_edge(b, t, 1)
    sb = graph.add_edge(s, b, 1)
    at = graph.add_edge(a, t, 1)
    solver = FordFulkerson(graph, s, t)

    first = solver.step()
    halfway = solver.result()
    second = solver.step()
    assert first is not None and second is not None
    assert first.changes == {sa.id: 1, ab.id: 1, bt.id: 1}
    assert first.total_flow == 1
    assert second.changes == {sb.id: 1, ab.id: -1, at.id: 1}
    assert second.total_flow == 2
    assert solver.step() is None

    final = solver.result()
    assert halfway == FlowResult(
        total_flow=1, edge_flows={sa.id: 1, ab.id: 1, bt.id: 1, sb.id: 0, at.id: 0},
        step_count=1, finished=False,
    )
    assert final == FlowResult(
        total_flow=2, edge_flows={sa.id: 1, ab.id: 0, bt.id: 1, sb.id: 1, at.id: 1},
        step_count=2, finished=True,
    )
    for snapshot in (halfway, final):
        flows = snapshot.edge_flows
        assert flows[sa.id] == flows[ab.id] + flows[at.id]
        assert flows[sb.id] + flows[ab.id] == flows[bt.id]

    assert FordFulkerson(graph, s, t).run() == final
    resumed = FordFulkerson(graph, s, t)
    resumed.step()
    assert resumed.run() == final
    assert resumed.run() == final


def test_unreachable_sink_finishes_without_an_augmentation() -> None:
    graph = Graph()
    s, a, t = [graph.add_vertex() for _ in range(3)]
    edge = graph.add_edge(s, a, 5)
    solver = FordFulkerson(graph, s, t)

    assert solver.result() == FlowResult(0, {edge.id: 0}, 0, False)
    assert solver.run() == FlowResult(0, {edge.id: 0}, 0, True)
    assert solver.result() == solver.run()


@pytest.mark.parametrize(
    "source,sink,error",
    [
        (1, 1, ValueError),
        (3, 2, ValueError),
        (1, 3, ValueError),
        (True, 2, TypeError),
        (1, 2.0, TypeError),
    ],
)
def test_solver_requires_distinct_existing_terminals(
    source: object, sink: object, error: type[Exception]
) -> None:
    graph = Graph()
    graph.add_vertex()
    graph.add_vertex()
    with pytest.raises(error):
        FordFulkerson(graph, source, sink)
