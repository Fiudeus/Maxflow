from flow import Graph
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
