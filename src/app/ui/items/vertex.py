from typing import TYPE_CHECKING, Literal

from PySide6.QtCore import Qt
from PySide6.QtGui import QColor, QFont, QPainter, QPen
from PySide6.QtWidgets import (
    QApplication,
    QGraphicsEllipseItem,
    QGraphicsItem,
    QGraphicsSimpleTextItem,
    QStyleOptionGraphicsItem,
    QWidget,
)

if TYPE_CHECKING:
    from .edge import EdgeItem


class VertexItem(QGraphicsEllipseItem):
    RADIUS = 23

    def __init__(self, vertex_id: int) -> None:
        radius = self.RADIUS
        super().__init__(-radius, -radius, 2 * radius, 2 * radius)
        self.vertex_id = vertex_id
        self._edges: set[EdgeItem] = set()
        self.setFlag(self.GraphicsItemFlag.ItemIsSelectable)
        self.setFlag(self.GraphicsItemFlag.ItemIsMovable)
        self.setFlag(self.GraphicsItemFlag.ItemSendsGeometryChanges)

        self._label = QGraphicsSimpleTextItem(self)
        self._label.setAcceptedMouseButtons(Qt.MouseButton.NoButton)
        font = self._label.font()
        font.setPixelSize(15)
        font.setWeight(QFont.Weight.Medium)
        self._label.setFont(font)
        self.set_role(None)

    def attach_edge(self, edge: "EdgeItem") -> None:
        self._edges.add(edge)

    def detach_edge(self, edge: "EdgeItem") -> None:
        self._edges.discard(edge)

    def incident_edges(self) -> tuple["EdgeItem", ...]:
        return tuple(self._edges)

    def itemChange(self, change: QGraphicsItem.GraphicsItemChange, value: object) -> object:
        if change == self.GraphicsItemChange.ItemPositionHasChanged:
            for edge in self._edges:
                edge.update_geometry()
        return super().itemChange(change, value)

    def set_role(self, role: Literal["S", "T"] | None) -> None:
        self.role = role
        if role is None:
            palette = QApplication.palette()
            self.setBrush(palette.base())
            self.setPen(QPen(QColor("#8190a1"), 2))
            self._label.setBrush(palette.text())
            self._label.setText(str(self.vertex_id))
        else:
            color = QColor("#1668ac" if role == "S" else "#ad4812")
            self.setBrush(QColor("#e4f2ff" if role == "S" else "#fff0df"))
            self.setPen(QPen(color, 2))
            self._label.setBrush(color)
            self._label.setText(f"{role} {self.vertex_id}")

        bounds = self._label.boundingRect()
        scale = min(1.0, (2 * self.RADIUS - 8) / bounds.width())
        self._label.setScale(scale)
        self._label.setPos(-bounds.center() * scale)

    def paint(
        self, painter: QPainter, option: QStyleOptionGraphicsItem, widget: QWidget | None = None
    ) -> None:
        if not self.isSelected():
            super().paint(painter, option, widget)
            return

        painter.setPen(QPen(option.palette.highlight(), 3))
        painter.setBrush(self.brush())
        painter.drawEllipse(self.rect().adjusted(0.5, 0.5, -0.5, -0.5))
