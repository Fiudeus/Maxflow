from PySide6.QtCore import QPointF, QRectF, Qt, Signal
from PySide6.QtGui import QBrush, QContextMenuEvent, QMouseEvent, QPainter, QPixmap, QResizeEvent
from PySide6.QtWidgets import QFrame, QGraphicsView, QMenu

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

    def contextMenuEvent(self, event: QContextMenuEvent) -> None:
        if self.itemAt(event.pos()) is not None:
            super().contextMenuEvent(event)
            return

        position = self.mapToScene(event.pos())
        menu = QMenu()
        create = menu.addAction("Создать вершину")
        menu.addSeparator()
        arrange = menu.addAction("Расположить по кругу")
        arrange.setEnabled(self.graph_scene.has_vertices())

        action = menu.exec(event.globalPos())
        if action is create:
            self.vertex_requested.emit(position)
        elif action is arrange:
            visible = self.mapToScene(self.viewport().rect()).boundingRect()
            self.graph_scene.arrange_in_circle(visible)
        event.accept()

    def mouseDoubleClickEvent(self, event: QMouseEvent) -> None:
        point = event.position().toPoint()
        if event.button() == Qt.MouseButton.LeftButton and self.itemAt(point) is None:
            self.vertex_requested.emit(self.mapToScene(point))
            event.accept()
            return
        super().mouseDoubleClickEvent(event)
