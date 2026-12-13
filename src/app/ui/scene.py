from math import cos, pi, sin

from PySide6.QtCore import QObject, QPointF, QRectF
from PySide6.QtWidgets import QGraphicsScene

from flow import Edge

from .items import EdgeItem, VertexItem


class GraphScene(QGraphicsScene):
    VERTEX_GAP = 8

    def __init__(self, parent: QObject | None = None) -> None:
        super().__init__(parent)
        self.setBspTreeDepth(8)
        self._vertices: dict[int, VertexItem] = {}
        self._edges: dict[int, EdgeItem] = {}
        self._by_endpoints: dict[tuple[int, int], EdgeItem] = {}
        self._terminal_ids: set[int] = set()

    def has_vertices(self) -> bool:
        return bool(self._vertices)

    def vertex_positions(self) -> dict[int, tuple[float, float]]:
        positions = {}
        for vertex_id, vertex in self._vertices.items():
            point = vertex.scenePos()
            positions[vertex_id] = (point.x(), point.y())
        return positions

    def clear(self) -> None:
        for edge in self._edges.values():
            self.removeItem(edge)
        self._edges.clear()
        self._by_endpoints.clear()
        self._vertices.clear()
        self._terminal_ids.clear()
        super().clear()

    def add_vertex(self, vertex_id: int, position: QPointF) -> None:
        if vertex_id in self._vertices:
            raise ValueError("Vertex already exists in the scene")

        vertex = VertexItem(vertex_id)
        vertex.setPos(position)
        self.addItem(vertex)
        self._vertices[vertex_id] = vertex

    def remove_vertex(self, vertex_id: int) -> None:
        vertex = self._vertices.pop(vertex_id)
        for edge in vertex.incident_edges():
            self.remove_edge(edge.edge_id)
        self._terminal_ids.discard(vertex_id)
        self.removeItem(vertex)

    def add_edge(self, edge: Edge) -> None:
        if edge.id in self._edges:
            raise ValueError("Edge already exists in the scene")

        source = self._vertices[edge.source]
        target = self._vertices[edge.target]
        item = EdgeItem(edge, source, target)
        reverse = self._by_endpoints.get((edge.target, edge.source))
        if reverse is not None:
            reverse.set_curved(True)
            item.set_curved(True)
        self.addItem(item)
        self._edges[edge.id] = item
        self._by_endpoints[item.endpoints] = item

    def select_edge(self, edge_id: int) -> None:
        self.clearSelection()
        self._edges[edge_id].setSelected(True)

    def update_edge(self, edge: Edge, flow: int) -> None:
        self._edges[edge.id].show_edge(edge, flow)

    def show_flow(self, edge_id: int, flow: int, change: int = 0) -> None:
        item = self._edges[edge_id]
        item.show_edge(item.edge, flow, change)

    def show_flows(self, flows: dict[int, int], changes: dict[int, int]) -> None:
        for edge_id in self._edges:
            self.show_flow(edge_id, flows.get(edge_id, 0), changes.get(edge_id, 0))

    def remove_edge(self, edge_id: int) -> None:
        edge = self._edges.pop(edge_id)
        source, target = edge.endpoints
        del self._by_endpoints[edge.endpoints]
        self.removeItem(edge)
        reverse = self._by_endpoints.get((target, source))
        if reverse is not None:
            reverse.set_curved(False)

    def show_terminals(self, source: int | None, sink: int | None) -> None:
        current = {i for i in (source, sink) if i is not None}
        for vertex_id in self._terminal_ids - current:
            self._vertices[vertex_id].set_role(None)
        if source is not None and self._vertices[source].role != "S":
            self._vertices[source].set_role("S")
        if sink is not None and self._vertices[sink].role != "T":
            self._vertices[sink].set_role("T")
        self._terminal_ids = current

    def arrange_in_circle(self, area: QRectF) -> None:
        count = len(self._vertices)
        if count == 0:
            return

        center = area.center()
        radius = 0.0
        if count > 1:
            diameter = 2 * VertexItem.RADIUS
            available_radius = min(area.width(), area.height()) / 2 - diameter
            min_radius = (diameter + self.VERTEX_GAP) / (2 * sin(pi / count))
            radius = max(available_radius, min_radius)

        for index, vertex_id in enumerate(sorted(self._vertices)):
            angle = pi + 2 * pi * index / count
            offset = QPointF(radius * cos(angle), radius * sin(angle))
            self._vertices[vertex_id].setPos(center + offset)
