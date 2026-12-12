import pytest

from flow import Graph, ResidualArc
from flow.residual import ResidualNetwork


def test_available_arcs_follow_changes_to_the_flow() -> None:
    graph = Graph()
    a = graph.add_vertex()
    b = graph.add_vertex()
    edge = graph.add_edge(a, b, 5)
    network = ResidualNetwork(graph)

    assert list(network.available_from(a)) == [ResidualArc(b, edge.id, True, 5)]
    assert list(network.available_from(b)) == []

    network.state.add_flow(edge.id, 3)
    assert list(network.available_from(a)) == [ResidualArc(b, edge.id, True, 2)]
    assert list(network.available_from(b)) == [ResidualArc(a, edge.id, False, 3)]

    network.state.add_flow(edge.id, 2)
    assert list(network.available_from(a)) == []
    network.state.cancel_flow(edge.id, 5)
    assert list(network.available_from(a)) == [ResidualArc(b, edge.id, True, 5)]
    assert list(network.available_from(b)) == []


def test_available_arcs_are_evaluated_on_demand(monkeypatch: pytest.MonkeyPatch) -> None:
    graph = Graph()
    a, b, c = [graph.add_vertex() for _ in range(3)]
    first = graph.add_edge(a, b, 5)
    second = graph.add_edge(a, c, 7)
    network = ResidualNetwork(graph)
    checked = []
    remaining = network.state.remaining_capacity

    def track_capacity(edge_id: int) -> int:
        checked.append(edge_id)
        return remaining(edge_id)

    monkeypatch.setattr(network.state, "remaining_capacity", track_capacity)
    arcs = network.available_from(a)
    assert checked == []
    assert next(arcs) == ResidualArc(b, first.id, True, 5)
    assert checked == [first.id]
    assert next(arcs) == ResidualArc(c, second.id, True, 7)
    assert checked == [first.id, second.id]


def test_opposite_edges_offer_distinct_arcs_to_the_same_vertex() -> None:
    graph = Graph()
    a = graph.add_vertex()
    b = graph.add_vertex()
    ab = graph.add_edge(a, b, 5)
    ba = graph.add_edge(b, a, 7)
    network = ResidualNetwork(graph)
    network.state.add_flow(ab.id, 3)

    assert set(network.available_from(b)) == {
        ResidualArc(a, ab.id, False, 3),
        ResidualArc(a, ba.id, True, 7),
    }


def test_isolated_vertex_and_zero_capacity_edge_offer_no_arcs() -> None:
    graph = Graph()
    a = graph.add_vertex()
    b = graph.add_vertex()
    isolated = graph.add_vertex()
    graph.add_edge(a, b, 0)
    network = ResidualNetwork(graph)

    assert list(network.available_from(isolated)) == []
    assert list(network.available_from(a)) == []
    assert list(network.available_from(b)) == []


def test_new_calculation_uses_edited_edges_and_starts_with_zero_flow() -> None:
    graph = Graph()
    a, b, c = [graph.add_vertex() for _ in range(3)]
    graph.add_edge(a, b, 5)
    ac = graph.add_edge(a, c, 7)
    original = ResidualNetwork(graph)
    original.state.add_flow(ac.id, 3)

    graph.remove_vertex(b)
    graph.set_capacity(ac.id, 4)
    with pytest.raises(RuntimeError, match="Graph changed"):
        original.available_from(a)
    edited = ResidualNetwork(graph)

    assert list(edited.available_from(a)) == [ResidualArc(c, ac.id, True, 4)]
    assert list(edited.available_from(c)) == []
