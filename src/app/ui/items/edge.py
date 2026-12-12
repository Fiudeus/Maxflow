from math import hypot

from PySide6.QtCore import QPointF, Qt
from PySide6.QtGui import QColor, QPainter, QPainterPath, QPainterPathStroker, QPen
from PySide6.QtWidgets import (
    QApplication,
    QGraphicsItem,
    QGraphicsPathItem,
    QGraphicsSimpleTextItem,
    QStyleOptionGraphicsItem,
    QWidget,
)

from flow import Edge

from .vertex import VertexItem


class EdgeItem(QGraphicsPathItem):
    HEAD_LENGTH = 10
    LABEL_GAP = 4
    HIT_WIDTH = 8
    HIGHLIGHT = QColor("#2563eb")

    def __init__(self, edge: Edge, source: VertexItem, target: VertexItem) -> None:
        super().__init__()
        self.edge_id = edge.id
        self._source = source
        self._target = target
        self.setFlag(self.GraphicsItemFlag.ItemIsSelectable)
        self.setZValue(-1)
        color = QColor("#64748b")
        self.setPen(QPen(color, 2))
        self.setBrush(color)

        self._label = QGraphicsSimpleTextItem(f"0/{edge.capacity}", self)
        self._label.setAcceptedMouseButtons(Qt.MouseButton.NoButton)
        self._label.setBrush(QApplication.palette().text())
        font = self._label.font()
        font.setPixelSize(14)
        self._label.setFont(font)

    def shape(self) -> QPainterPath:
        stroker = QPainterPathStroker()
        stroker.setWidth(self.HIT_WIDTH)
        return stroker.createStroke(self.path())

    def paint(
        self, painter: QPainter, option: QStyleOptionGraphicsItem, widget: QWidget | None = None
    ) -> None:
        if not self.isSelected():
            super().paint(painter, option, widget)
            return

        painter.setPen(QPen(self.HIGHLIGHT, 2))
        painter.setBrush(self.HIGHLIGHT)
        painter.drawPath(self.path())

    def itemChange(self, change: QGraphicsItem.GraphicsItemChange, value: object) -> object:
        if change == self.GraphicsItemChange.ItemSceneHasChanged:
            if value is None:
                self._source.detach_edge(self)
                self._target.detach_edge(self)
            else:
                self._source.attach_edge(self)
                self._target.attach_edge(self)
                self.update_geometry()
        return super().itemChange(change, value)

    def update_geometry(self) -> None:
        source = self._source.scenePos()
        target = self._target.scenePos()
        delta = target - source
        distance = hypot(delta.x(), delta.y())
        gap = distance - 2 * VertexItem.RADIUS
        if gap <= 0:
            self.hide()
            return

        direction = delta / distance
        normal = QPointF(direction.y(), -direction.x())
        start = source + direction * VertexItem.RADIUS
        tip = target - direction * VertexItem.RADIUS
        length = min(self.HEAD_LENGTH, gap)
        base = tip - direction * length
        wing = normal * (length / 2)

        path = QPainterPath(start)
        path.lineTo(base)
        path.moveTo(tip)
        path.lineTo(base + wing)
        path.lineTo(base - wing)
        path.closeSubpath()
        self.setPath(path)

        self._position_label((start + tip) / 2, normal, gap)
        self.show()

    def _position_label(self, midpoint: QPointF, normal: QPointF, gap: float) -> None:
        bounds = self._label.boundingRect()
        half_diagonal = hypot(bounds.width(), bounds.height()) / 2
        extra = max(0, VertexItem.RADIUS - gap / 2)
        offset = half_diagonal + self.LABEL_GAP + extra
        self._label.setPos(midpoint + normal * offset - bounds.center())
