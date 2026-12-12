from math import hypot

from PySide6.QtCore import QPointF, QRectF, Qt
from PySide6.QtGui import QColor, QPainter, QPainterPath, QPainterPathStroker, QPen, QPolygonF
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
    MAX_BEND = 54
    LABEL_GAP = 4
    HIT_WIDTH = 8
    HIGHLIGHT = QColor("#2563eb")
    FORWARD = QColor("#008565")
    BACKWARD = QColor("#c2410c")

    def __init__(self, edge: Edge, source: VertexItem, target: VertexItem) -> None:
        super().__init__()
        self.edge = edge
        self._source = source
        self._target = target
        self._curved = False
        self._change = 0
        self._head = QPolygonF()
        self.setFlag(self.GraphicsItemFlag.ItemIsSelectable)
        self.setZValue(-1)
        self.setPen(QPen(QColor("#64748b"), 2))

        self._label = QGraphicsSimpleTextItem(f"0/{edge.capacity}", self)
        self._label.setAcceptedMouseButtons(Qt.MouseButton.NoButton)
        self._label.setBrush(QApplication.palette().text())
        font = self._label.font()
        font.setPixelSize(14)
        self._label.setFont(font)

    @property
    def edge_id(self) -> int:
        return self.edge.id

    @property
    def endpoints(self) -> tuple[int, int]:
        return self.edge.source, self.edge.target

    def show_edge(self, edge: Edge, flow: int, change: int = 0) -> None:
        self.edge = edge
        text = f"{flow}/{edge.capacity}"
        if change:
            sign = "+" if change > 0 else "−"
            text += f"  ({sign}{abs(change)})"
        if self._label.text() == text:
            return

        self.prepareGeometryChange()
        self._change = change
        self._label.setText(text)
        self._label.setBrush(self._path_color() if change else QApplication.palette().text())
        self.setZValue(-0.5 if change else -1)
        if self.scene() is not None:
            self.update_geometry()
        self.update()

    def _path_color(self) -> QColor:
        if self._change > 0:
            return self.FORWARD
        if self._change < 0:
            return self.BACKWARD
        return self.HIGHLIGHT if self.isSelected() else self.pen().color()

    def set_curved(self, curved: bool) -> None:
        self._curved = curved
        if self.scene() is not None:
            self.update_geometry()

    def boundingRect(self) -> QRectF:
        label = self._label.mapRectToParent(self._label.boundingRect())
        return super().boundingRect().united(label)

    def shape(self) -> QPainterPath:
        stroker = QPainterPathStroker()
        stroker.setWidth(self.HIT_WIDTH)
        path = self.path()
        path.addPolygon(self._head)
        path.closeSubpath()
        shape = stroker.createStroke(path)
        shape.addRect(self._label.mapRectToParent(self._label.boundingRect()))
        return shape

    def paint(
        self, painter: QPainter, option: QStyleOptionGraphicsItem, widget: QWidget | None = None
    ) -> None:
        color = self._path_color()
        painter.setBrush(Qt.BrushStyle.NoBrush)
        if self._change and self.isSelected():
            painter.setPen(QPen(self.HIGHLIGHT, 7))
            painter.drawPath(self.path())
        painter.setPen(QPen(color, 3 if self._change else 2))
        painter.drawPath(self.path())
        painter.setBrush(color)
        painter.drawPolygon(self._head)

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
        bend = min(distance * 0.34, self.MAX_BEND) if self._curved else 0
        control = (source + target) / 2 + normal * bend
        side = hypot(distance / 2, bend)
        outgoing = (control - source) / side
        incoming = (target - control) / side
        start = source + outgoing * VertexItem.RADIUS
        tip = target - incoming * VertexItem.RADIUS

        path = QPainterPath(start)
        if self._curved:
            path.quadTo(control, tip)
        else:
            path.lineTo(tip)

        self._position_label(path.pointAtPercent(0.5), normal, gap)
        if self._change < 0:
            self._head = self._arrowhead(start, -outgoing, gap)
        else:
            self._head = self._arrowhead(tip, incoming, gap)
        self.setPath(path)
        self.show()

    def _arrowhead(self, tip: QPointF, direction: QPointF, gap: float) -> QPolygonF:
        length = min(self.HEAD_LENGTH, gap)
        base = tip - direction * length
        wing = QPointF(direction.y(), -direction.x()) * (length / 2)
        return QPolygonF([tip, base + wing, base - wing])

    def _position_label(self, midpoint: QPointF, normal: QPointF, gap: float) -> None:
        bounds = self._label.boundingRect()
        half_diagonal = hypot(bounds.width(), bounds.height()) / 2
        extra = max(0, VertexItem.RADIUS - gap / 2)
        offset = half_diagonal + self.LABEL_GAP + extra
        self._label.setPos(midpoint + normal * offset - bounds.center())
