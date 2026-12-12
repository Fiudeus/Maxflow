from PySide6.QtGui import QColor, QFont, QPen
from PySide6.QtWidgets import QApplication, QGraphicsEllipseItem, QGraphicsSimpleTextItem


class VertexItem(QGraphicsEllipseItem):
    RADIUS = 23

    def __init__(self, vertex_id: int) -> None:
        radius = self.RADIUS
        super().__init__(-radius, -radius, 2 * radius, 2 * radius)
        self.vertex_id = vertex_id

        palette = QApplication.palette()
        self.setBrush(palette.base())
        self.setPen(QPen(QColor("#8190a1"), 2))

        label = QGraphicsSimpleTextItem(str(vertex_id), self)
        font = label.font()
        font.setPixelSize(15)
        font.setWeight(QFont.Weight.Medium)
        label.setFont(font)
        label.setBrush(palette.text())
        label.setPos(-label.boundingRect().center())
