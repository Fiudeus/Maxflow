from PySide6.QtCore import QLineF, QPoint, QPointF, QRectF, Qt, Signal
from PySide6.QtGui import (
    QBrush,
    QContextMenuEvent,
    QCursor,
    QMouseEvent,
    QPainter,
    QPen,
    QPixmap,
    QResizeEvent,
    QShortcut,
    QTransform,
    QWheelEvent,
)
from PySide6.QtWidgets import QFrame, QGraphicsLineItem, QGraphicsView, QLabel, QMenu

from flow import Edge

from .items import EdgeItem, VertexItem
from .scene import GraphScene


class GraphCanvas(QGraphicsView):
    ZOOM_STEP = 1.2
    MIN_ZOOM = 0.001
    MAX_ZOOM = 4.0
    FIT_MARGIN = 20

    vertex_requested = Signal(QPointF)
    edge_requested = Signal(object, object)
    vertex_removal_requested = Signal(object)
    edge_removal_requested = Signal(object)
    source_requested = Signal(object)
    sink_requested = Signal(object)

    def __init__(self) -> None:
        super().__init__()
        self.graph_scene = GraphScene(self)
        self.setScene(self.graph_scene)
        self.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        self.setVerticalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        self.setResizeAnchor(self.ViewportAnchor.AnchorViewCenter)
        self.setRenderHint(QPainter.RenderHint.Antialiasing)
        self.setFrameShape(QFrame.Shape.NoFrame)
        self.setMinimumWidth(240)

        self._pan_start: QPoint | None = None
        self._edge_source: VertexItem | None = None
        self._preview = QGraphicsLineItem()
        self._preview.setPen(QPen(EdgeItem.HIGHLIGHT, 2, Qt.PenStyle.DashLine))
        self._preview.setZValue(-2)
        QShortcut(Qt.Key.Key_Escape, self, self.cancel_edge_creation)

        tile = QPixmap(18, 18)
        tile.fill(self.palette().base().color())
        dot = self.palette().text().color()
        dot.setAlpha(42)
        with QPainter(tile) as painter:
            painter.fillRect(8, 8, 2, 2, dot)
        self.setBackgroundBrush(QBrush(tile))

        self._empty_hint = QLabel(
            "<h3>Создайте первую вершину</h3>"
            "Дважды щёлкните по полотну<br>"
            "или нажмите правую кнопку мыши.",
            self.viewport(),
        )
        self._empty_hint.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self._empty_hint.setWordWrap(True)
        self._empty_hint.setMargin(12)
        self._empty_hint.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents)

    def set_graph_empty(self, empty: bool) -> None:
        self._empty_hint.setVisible(empty)
        if empty:
            self.resetTransform()
            self.setSceneRect(QRectF(self.viewport().rect()))

    def reset_graph(
        self,
        vertex_ids: frozenset[int],
        edges: tuple[Edge, ...],
        positions: dict[int, tuple[float, float]] | None = None,
    ) -> None:
        self.cancel_edge_creation()
        self.graph_scene.clear()
        area = QRectF(self.viewport().rect())
        for vertex_id in vertex_ids:
            point = area.center() if positions is None else QPointF(*positions[vertex_id])
            self.graph_scene.add_vertex(vertex_id, point)
        if positions is None:
            self.graph_scene.arrange_in_circle(area)
        for edge in edges:
            self.graph_scene.add_edge(edge)
        if self.isVisible():
            self._fit_graph()

    def resizeEvent(self, event: QResizeEvent) -> None:
        super().resizeEvent(event)
        self._empty_hint.setGeometry(self.viewport().rect())
        if not self.graph_scene.has_vertices():
            self.setSceneRect(QRectF(self.viewport().rect()))
        elif not event.oldSize().isValid():
            self._fit_graph()
        else:
            self._center_view(self._visible_area().center())

    def _visible_area(self) -> QRectF:
        return self.mapToScene(self.viewport().rect()).boundingRect()

    def _center_view(self, center: QPointF) -> None:
        area = self._visible_area()
        area.moveCenter(center)
        # Leave room to scroll in every direction, even for a single vertex.
        width, height = area.width(), area.height()
        self.setSceneRect(area.adjusted(-width, -height, width, height))
        self.centerOn(center)

    def _fit_graph(self) -> None:
        bounds = self.graph_scene.itemsBoundingRect()
        if bounds.isEmpty():
            return
        width = max(1, self.viewport().width() - 2 * self.FIT_MARGIN)
        height = max(1, self.viewport().height() - 2 * self.FIT_MARGIN)
        zoom = min(1.0, width / bounds.width(), height / bounds.height())
        self.setTransform(QTransform.fromScale(zoom, zoom))
        self._center_view(bounds.center())

    def wheelEvent(self, event: QWheelEvent) -> None:
        event.accept()
        if not self.graph_scene.has_vertices():
            return
        steps = event.angleDelta().y() / 120
        current = self.transform().m11()
        minimum = min(self.MIN_ZOOM, current)
        zoom = max(minimum, min(self.MAX_ZOOM, current * self.ZOOM_STEP**steps))
        if zoom == current:
            return
        point = event.position().toPoint()
        anchor = self.mapToScene(point)
        self.setTransform(QTransform.fromScale(zoom, zoom))
        offset = anchor - self.mapToScene(point)
        self._center_view(self._visible_area().center() + offset)

    def contextMenuEvent(self, event: QContextMenuEvent) -> None:
        if self._edge_source is not None:
            self.cancel_edge_creation()
            event.accept()
            return

        item = self.itemAt(event.pos())
        if item is not None:
            item = item.topLevelItem()
            if isinstance(item, VertexItem):
                self._show_vertex_menu(item, event.globalPos())
            elif isinstance(item, EdgeItem):
                self._show_edge_menu(item, event.globalPos())
            else:
                super().contextMenuEvent(event)
                return
            event.accept()
            return

        position = self.mapToScene(event.pos())
        menu = QMenu()
        create = menu.addAction("Создать вершину")
        menu.addSeparator()
        arrange = menu.addAction("Расположить по кругу")
        arrange.setEnabled(self.graph_scene.has_vertices())
        fit = menu.addAction("Вписать граф в окно")
        fit.setEnabled(self.graph_scene.has_vertices())

        action = menu.exec(event.globalPos())
        if action is create:
            self.vertex_requested.emit(position)
        elif action is arrange:
            self.graph_scene.arrange_in_circle(QRectF(self.viewport().rect()))
            self._fit_graph()
        elif action is fit:
            self._fit_graph()
        event.accept()

    def _show_vertex_menu(self, vertex: VertexItem, position: QPoint) -> None:
        menu = QMenu()
        add_edge = menu.addAction("Добавить ребро")
        menu.addSeparator()
        is_source = vertex.role == "S"
        is_sink = vertex.role == "T"
        source = menu.addAction("Снять роль истока" if is_source else "Назначить истоком")
        sink = menu.addAction("Снять роль стока" if is_sink else "Назначить стоком")
        source.setEnabled(not is_sink)
        sink.setEnabled(not is_source)
        menu.addSeparator()
        remove = menu.addAction("Удалить вершину")

        action = menu.exec(position)
        if action is add_edge:
            self._start_edge(vertex)
        elif action is source:
            self.source_requested.emit(None if is_source else vertex.vertex_id)
        elif action is sink:
            self.sink_requested.emit(None if is_sink else vertex.vertex_id)
        elif action is remove:
            self.vertex_removal_requested.emit(vertex.vertex_id)

    def _show_edge_menu(self, edge: EdgeItem, position: QPoint) -> None:
        menu = QMenu()
        remove = menu.addAction("Удалить ребро")
        if menu.exec(position) is remove:
            self.edge_removal_requested.emit(edge.edge_id)

    def _start_edge(self, vertex: VertexItem) -> None:
        self._edge_source = vertex
        self.setMouseTracking(True)
        self.viewport().setCursor(Qt.CursorShape.CrossCursor)
        cursor = self.viewport().mapFromGlobal(QCursor.pos())
        self._preview.setLine(QLineF(vertex.scenePos(), self.mapToScene(cursor)))
        self.graph_scene.addItem(self._preview)

    def cancel_edge_creation(self) -> None:
        if self._edge_source is None:
            return
        self.graph_scene.removeItem(self._preview)
        self._edge_source = None
        self.viewport().unsetCursor()
        self.setMouseTracking(False)

    def mousePressEvent(self, event: QMouseEvent) -> None:
        if event.button() == Qt.MouseButton.MiddleButton and self.graph_scene.has_vertices():
            self._pan_start = event.position().toPoint()
            self.viewport().setCursor(Qt.CursorShape.ClosedHandCursor)
            event.accept()
            return
        if self._edge_source is not None or event.button() == Qt.MouseButton.RightButton:
            event.accept()
            return
        super().mousePressEvent(event)

    def mouseMoveEvent(self, event: QMouseEvent) -> None:
        if self._pan_start is not None:
            point = event.position().toPoint()
            shift = self.mapToScene(self._pan_start) - self.mapToScene(point)
            self._center_view(self._visible_area().center() + shift)
            self._pan_start = point
            event.accept()
            return
        if self._edge_source is not None:
            cursor = self.mapToScene(event.position().toPoint())
            self._preview.setLine(QLineF(self._edge_source.scenePos(), cursor))
            event.accept()
            return
        super().mouseMoveEvent(event)

    def mouseReleaseEvent(self, event: QMouseEvent) -> None:
        if event.button() == Qt.MouseButton.MiddleButton and self._pan_start is not None:
            self._pan_start = None
            if self._edge_source is None:
                self.viewport().unsetCursor()
            else:
                self.viewport().setCursor(Qt.CursorShape.CrossCursor)
            event.accept()
            return
        if self._edge_source is not None and event.button() == Qt.MouseButton.LeftButton:
            source_id = self._edge_source.vertex_id
            self.cancel_edge_creation()
            point = event.position().toPoint()
            item = self.itemAt(point) if self.viewport().rect().contains(point) else None
            target = item.topLevelItem() if item is not None else None
            if isinstance(target, VertexItem):
                self.edge_requested.emit(source_id, target.vertex_id)
            event.accept()
            return
        super().mouseReleaseEvent(event)

    def mouseDoubleClickEvent(self, event: QMouseEvent) -> None:
        if self._edge_source is not None:
            event.accept()
            return
        point = event.position().toPoint()
        if event.button() == Qt.MouseButton.LeftButton and self.itemAt(point) is None:
            self.vertex_requested.emit(self.mapToScene(point))
            event.accept()
            return
        super().mouseDoubleClickEvent(event)
