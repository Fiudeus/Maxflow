from collections.abc import Iterable
from dataclasses import dataclass, replace
from typing import Self


@dataclass(frozen=True)
class Edge:
    id: int
    source: int
    target: int
    capacity: int


class Graph:
    """A directed graph with integer edge capacities."""

    def __init__(self) -> None:
        self._incident: dict[int, dict[int, Edge]] = {}
        self._edges: dict[int, Edge] = {}
        self._endpoints: set[tuple[int, int]] = set()
        self._next_vertex_id = 1
        self._next_edge_id = 1
        self._revision = 0

    @classmethod
    def from_records(cls, vertices: Iterable[int], edges: Iterable[Edge]) -> Self:
        """Build a graph with the supplied IDs and edge order."""
        graph = cls()
        for vertex_id in vertices:
            cls._validate_id(vertex_id)
            if vertex_id in graph._incident:
                raise ValueError("Duplicate vertex ID")
            graph._incident[vertex_id] = {}

        for edge in edges:
            if not isinstance(edge, Edge):
                raise TypeError("Expected an Edge")
            cls._validate_id(edge.id)
            if edge.id in graph._edges:
                raise ValueError("Duplicate edge ID")
            graph._insert_edge(edge)

        graph._next_vertex_id = max(graph._incident, default=0) + 1
        graph._next_edge_id = max(graph._edges, default=0) + 1
        return graph

    @property
    def revision(self) -> int:
        """Identify the current structure and capacities of this graph."""
        return self._revision

    @property
    def vertex_count(self) -> int:
        return len(self._incident)

    @property
    def edge_count(self) -> int:
        return len(self._edges)

    @property
    def vertices(self) -> frozenset[int]:
        return frozenset(self._incident)

    @property
    def edges(self) -> tuple[Edge, ...]:
        return tuple(self._edges.values())

    def has_vertex(self, vertex_id: int) -> bool:
        if type(vertex_id) is not int:
            raise TypeError("Vertex ID must be an integer")
        return vertex_id in self._incident

    def incident_edges(self, vertex_id: int) -> tuple[Edge, ...]:
        """Return incoming and outgoing edges in insertion order."""
        if type(vertex_id) is not int:
            raise TypeError("Vertex ID must be an integer")
        return tuple(self._incident[vertex_id].values())

    def add_vertex(self) -> int:
        vertex_id = self._next_vertex_id
        self._incident[vertex_id] = {}
        self._next_vertex_id += 1
        self._revision += 1
        return vertex_id

    def remove_vertex(self, vertex_id: int) -> None:
        for edge in self.incident_edges(vertex_id):
            self._remove_edge(edge)
        del self._incident[vertex_id]
        self._revision += 1

    def add_edge(self, source: int, target: int, capacity: int) -> Edge:
        edge = Edge(self._next_edge_id, source, target, capacity)
        self._insert_edge(edge)
        self._next_edge_id += 1
        self._revision += 1
        return edge

    def _insert_edge(self, edge: Edge) -> None:
        source, target = edge.source, edge.target
        if type(source) is not int or type(target) is not int:
            raise TypeError("Vertex IDs must be integers")
        if source not in self._incident or target not in self._incident:
            raise ValueError("Both edge endpoints must exist")
        if source == target:
            raise ValueError("Self-loops are not allowed")
        self._validate_capacity(edge.capacity)

        endpoints = (source, target)
        if endpoints in self._endpoints:
            raise ValueError(f"Edge {source} -> {target} already exists")

        self._store_edge(edge)
        self._endpoints.add(endpoints)

    def set_capacity(self, edge_id: int, capacity: int) -> Edge:
        edge = self._edge_by_id(edge_id)
        self._validate_capacity(capacity)
        if capacity == edge.capacity:
            return edge
        updated = replace(edge, capacity=capacity)
        self._store_edge(updated)
        self._revision += 1
        return updated

    def _store_edge(self, edge: Edge) -> None:
        self._edges[edge.id] = edge
        self._incident[edge.source][edge.id] = edge
        self._incident[edge.target][edge.id] = edge

    def remove_edge(self, edge_id: int) -> None:
        self._remove_edge(self._edge_by_id(edge_id))
        self._revision += 1

    def _remove_edge(self, edge: Edge) -> None:
        del self._incident[edge.source][edge.id]
        del self._incident[edge.target][edge.id]
        self._endpoints.remove((edge.source, edge.target))
        del self._edges[edge.id]

    def _edge_by_id(self, edge_id: int) -> Edge:
        if type(edge_id) is not int:
            raise TypeError("Edge ID must be an integer")
        return self._edges[edge_id]

    @staticmethod
    def _validate_id(value: int) -> None:
        if type(value) is not int:
            raise TypeError("ID must be an integer")
        if value <= 0:
            raise ValueError("ID must be positive")

    @staticmethod
    def _validate_capacity(capacity: int) -> None:
        if type(capacity) is not int:
            raise TypeError("Capacity must be an integer")
        if capacity < 0:
            raise ValueError("Capacity must be non-negative")
