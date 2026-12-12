from math import cos, pi, sin

from PySide6.QtCore import QObject, QPointF, QRectF, Qt
from PySide6.QtWidgets import QGraphicsScene, QGraphicsSceneMouseEvent

from .items import VertexItem


class GraphScene(QGraphicsScene):
    VERTEX_GAP = 8

    def __init__(self, parent: QObject | None = None) -> None:
        super().__init__(parent)
        self._vertices: dict[int, VertexItem] = {}
        self._terminal_ids: set[int] = set()

    def has_vertices(self) -> bool:
        return bool(self._vertices)

    def clear(self) -> None:
        for vertex in self._vertices.values():
            self._remove_incident_edges(vertex)
        self._vertices.clear()
        self._terminal_ids.clear()
        super().clear()

    def mouseReleaseEvent(self, event: QGraphicsSceneMouseEvent) -> None:
        super().mouseReleaseEvent(event)
        if event.button() == Qt.MouseButton.LeftButton:
            bounds = self.sceneRect()
            for item in self.selectedItems():
                bounds = bounds.united(item.sceneBoundingRect())
            self.setSceneRect(bounds)

    def add_vertex(self, vertex_id: int, position: QPointF) -> None:
        if vertex_id in self._vertices:
            raise ValueError("Vertex already exists in the scene")

        vertex = VertexItem(vertex_id)
        vertex.setPos(position)
        self.addItem(vertex)
        self._vertices[vertex_id] = vertex

    def remove_vertex(self, vertex_id: int) -> None:
        vertex = self._vertices.pop(vertex_id)
        self._remove_incident_edges(vertex)
        self._terminal_ids.discard(vertex_id)
        self.removeItem(vertex)

    def _remove_incident_edges(self, vertex: VertexItem) -> None:
        for edge in vertex.incident_edges():
            self.removeItem(edge)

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

        self.setSceneRect(area.united(self.itemsBoundingRect()))
