import pytest

from flow import FlowResult, FordFulkerson, Graph, ResidualArc
from flow.ford_fulkerson import _find_path
from flow.residual import ResidualNetwork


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


def test_editing_edge_flows_does_not_affect_the_next_result() -> None:
    graph = Graph()
    s, t = graph.add_vertex(), graph.add_vertex()
    edge = graph.add_edge(s, t, 5)
    solver = FordFulkerson(graph, s, t)

    snapshot = solver.run()
    snapshot.edge_flows[edge.id] = 100

    assert solver.result().edge_flows == {edge.id: 5}


def test_unreachable_sink_finishes_without_an_augmentation() -> None:
    graph = Graph()
    s, a, t = [graph.add_vertex() for _ in range(3)]
    edge = graph.add_edge(s, a, 5)
    solver = FordFulkerson(graph, s, t)

    assert solver.result() == FlowResult(0, {edge.id: 0}, 0, False)
    assert solver.run() == FlowResult(0, {edge.id: 0}, 0, True)
    assert solver.result() == solver.run()


def test_edited_graph_cannot_mix_old_capacities_with_new_paths() -> None:
    graph = Graph()
    s, a, t = [graph.add_vertex() for _ in range(3)]
    direct = graph.add_edge(s, t, 5)
    via_a = graph.add_edge(s, a, 2)
    graph.add_edge(a, t, 2)
    solver = FordFulkerson(graph, s, t)
    assert FordFulkerson(graph, s, t).run().total_flow == 7

    graph.set_capacity(direct.id, 1)
    graph.remove_edge(via_a.id)

    with pytest.raises(RuntimeError, match="Graph changed"):
        solver.run()
    assert FordFulkerson(graph, s, t).run().total_flow == 1


@pytest.mark.parametrize("after_step", [False, True])
@pytest.mark.parametrize(
    "edit", ["capacity", "add_edge", "remove_edge", "add_vertex", "remove_vertex"]
)
def test_graph_edit_invalidates_calculation(edit: str, after_step: bool) -> None:
    graph = Graph()
    s, a, t = [graph.add_vertex() for _ in range(3)]
    direct = graph.add_edge(s, t, 5)
    graph.add_edge(s, a, 2)
    graph.add_edge(a, t, 2)
    solver = FordFulkerson(graph, s, t)
    if after_step:
        solver.step()

    if edit == "capacity":
        graph.set_capacity(direct.id, 1)
    elif edit == "add_edge":
        graph.add_edge(t, s, 1)
    elif edit == "remove_edge":
        graph.remove_edge(direct.id)
    elif edit == "add_vertex":
        graph.add_vertex()
    else:
        graph.remove_vertex(a)

    for operation in (solver.step, solver.run, solver.result):
        with pytest.raises(RuntimeError, match="Graph changed"):
            operation()
    with pytest.raises(RuntimeError, match="Graph changed"):
        _ = solver.finished


def test_failed_and_redundant_edits_preserve_independent_calculations() -> None:
    graph = Graph()
    s, t = graph.add_vertex(), graph.add_vertex()
    edge = graph.add_edge(s, t, 5)
    first = FordFulkerson(graph, s, t)
    second = FordFulkerson(graph, s, t)
    first.step()
    with pytest.raises(ValueError):
        graph.set_capacity(edge.id, -1)
    graph.set_capacity(edge.id, 5)

    assert second.result().total_flow == 0
    assert first.run().total_flow == second.run().total_flow == 5
    graph.remove_vertex(t)
    with pytest.raises(RuntimeError, match="Graph changed"):
        first.result()
    with pytest.raises(RuntimeError, match="Graph changed"):
        second.run()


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
