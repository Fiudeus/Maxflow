from PySide6.QtCore import QObject, QPointF
from PySide6.QtWidgets import QGraphicsScene

from .items import VertexItem


class GraphScene(QGraphicsScene):
    def __init__(self, parent: QObject | None = None) -> None:
        super().__init__(parent)
        self._vertices: dict[int, VertexItem] = {}

    def add_vertex(self, vertex_id: int, position: QPointF) -> None:
        if vertex_id in self._vertices:
            raise ValueError("Vertex already exists in the scene")

        vertex = VertexItem(vertex_id)
        vertex.setPos(position)
        self.addItem(vertex)
        self._vertices[vertex_id] = vertex
