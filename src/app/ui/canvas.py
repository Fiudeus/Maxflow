from PySide6.QtGui import QBrush, QPainter, QPixmap
from PySide6.QtWidgets import QFrame, QGraphicsView

from .scene import GraphScene


class GraphCanvas(QGraphicsView):
    def __init__(self) -> None:
        super().__init__()
        self.graph_scene = GraphScene(self)
        self.setScene(self.graph_scene)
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
