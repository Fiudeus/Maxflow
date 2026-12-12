from PySide6.QtCore import QPointF, QRectF, Qt, Signal
from PySide6.QtGui import QBrush, QMouseEvent, QPainter, QPixmap, QResizeEvent
from PySide6.QtWidgets import QFrame, QGraphicsView

from .scene import GraphScene


class GraphCanvas(QGraphicsView):
    vertex_requested = Signal(QPointF)

    def __init__(self) -> None:
        super().__init__()
        self.graph_scene = GraphScene(self)
        self.setScene(self.graph_scene)
        self.setAlignment(Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignTop)
        self.setRenderHint(QPainter.RenderHint.Antialiasing)
        self.setFrameShape(QFrame.Shape.NoFrame)
        self.setMinimumWidth(240)

        tile = QPixmap(18, 18)
        tile.fill(self.palette().base().color())
        dot = self.palette().text().color()
        dot.setAlpha(42)
        with QPainter(tile) as painter:
            painter.fillRect(8, 8, 2, 2, dot)
        self.setBackgroundBrush(QBrush(tile))

    def resizeEvent(self, event: QResizeEvent) -> None:
        super().resizeEvent(event)
        visible = QRectF(self.viewport().rect())
        bounds = self.graph_scene.itemsBoundingRect()
        self.graph_scene.setSceneRect(visible.united(bounds))

    def mousePressEvent(self, event: QMouseEvent) -> None:
        if event.button() == Qt.MouseButton.RightButton and self._try_request_vertex(event):
            return
        super().mousePressEvent(event)

    def mouseDoubleClickEvent(self, event: QMouseEvent) -> None:
        if event.button() == Qt.MouseButton.LeftButton and self._try_request_vertex(event):
            return
        super().mouseDoubleClickEvent(event)

    def _try_request_vertex(self, event: QMouseEvent) -> bool:
        point = event.position().toPoint()
        if self.itemAt(point) is not None:
            return False

        self.vertex_requested.emit(self.mapToScene(point))
        event.accept()
        return True
