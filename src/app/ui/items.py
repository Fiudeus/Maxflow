from PySide6.QtCore import Qt
from PySide6.QtGui import QColor, QFont, QPainter, QPen
from PySide6.QtWidgets import (
    QApplication,
    QGraphicsEllipseItem,
    QGraphicsSimpleTextItem,
    QStyleOptionGraphicsItem,
    QWidget,
)


class VertexItem(QGraphicsEllipseItem):
    RADIUS = 23

    def __init__(self, vertex_id: int) -> None:
        radius = self.RADIUS
        super().__init__(-radius, -radius, 2 * radius, 2 * radius)
        self.vertex_id = vertex_id
        self.setFlag(self.GraphicsItemFlag.ItemIsSelectable)
        self.setFlag(self.GraphicsItemFlag.ItemIsMovable)

        palette = QApplication.palette()
        self.setBrush(palette.base())
        self.setPen(QPen(QColor("#8190a1"), 2))

        label = QGraphicsSimpleTextItem(str(vertex_id), self)
        label.setAcceptedMouseButtons(Qt.MouseButton.NoButton)
        font = label.font()
        font.setPixelSize(15)
        font.setWeight(QFont.Weight.Medium)
        label.setFont(font)
        label.setBrush(palette.text())
        label.setPos(-label.boundingRect().center())

    def paint(
        self, painter: QPainter, option: QStyleOptionGraphicsItem, widget: QWidget | None = None
    ) -> None:
        if not self.isSelected():
            super().paint(painter, option, widget)
            return

        painter.setPen(QPen(option.palette.highlight(), 3))
        painter.setBrush(self.brush())
        painter.drawEllipse(self.rect().adjusted(0.5, 0.5, -0.5, -0.5))
