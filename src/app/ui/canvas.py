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
)
from PySide6.QtWidgets import QFrame, QGraphicsLineItem, QGraphicsView, QLabel, QMenu

from flow import Edge

from .items import EdgeItem, VertexItem
from .scene import GraphScene


class GraphCanvas(QGraphicsView):
    vertex_requested = Signal(QPointF)
    edge_requested = Signal(int, int)
    vertex_removal_requested = Signal(int)
    edge_removal_requested = Signal(int)
    source_requested = Signal(object)
    sink_requested = Signal(object)

    def __init__(self) -> None:
        super().__init__()
        self.graph_scene = GraphScene(self)
        self.setScene(self.graph_scene)
        self.setAlignment(Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignTop)
        self.setRenderHint(QPainter.RenderHint.Antialiasing)
        self.setFrameShape(QFrame.Shape.NoFrame)
        self.setMinimumWidth(240)

        self._edge_source: VertexItem | None = None
        self._preview = QGraphicsLineItem()
        self._preview.setPen(QPen(EdgeItem.HIGHLIGHT, 2, Qt.PenStyle.DashLine))
        self._preview.setZValue(-2)
        QShortcut(Qt.Key.Key_Escape, self, self._clear_edge_preview)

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

    def show_empty_hint(self, visible: bool) -> None:
        self._empty_hint.setVisible(visible)

    def reset_graph(self, vertex_ids: frozenset[int], edges: tuple[Edge, ...]) -> None:
        self._clear_edge_preview()
        self.graph_scene.clear()
        self.resetTransform()
        area = QRectF(self.viewport().rect())
        self.graph_scene.setSceneRect(area)
        for vertex_id in vertex_ids:
            self.graph_scene.add_vertex(vertex_id, area.center())
        self.graph_scene.arrange_in_circle(area)
        for edge in edges:
            self.graph_scene.add_edge(edge)

    def resizeEvent(self, event: QResizeEvent) -> None:
        super().resizeEvent(event)
        self._empty_hint.setGeometry(self.viewport().rect())
        visible = QRectF(self.viewport().rect())
        bounds = self.graph_scene.itemsBoundingRect()
        self.graph_scene.setSceneRect(visible.united(bounds))

    def contextMenuEvent(self, event: QContextMenuEvent) -> None:
        if self._edge_source is not None:
            self._clear_edge_preview()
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

        action = menu.exec(event.globalPos())
        if action is create:
            self.vertex_requested.emit(position)
        elif action is arrange:
            visible = self.mapToScene(self.viewport().rect()).boundingRect()
            self.graph_scene.arrange_in_circle(visible)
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

    def _clear_edge_preview(self) -> None:
        if self._edge_source is None:
            return
        self.graph_scene.removeItem(self._preview)
        self._edge_source = None
        self.viewport().unsetCursor()
        self.setMouseTracking(False)

    def mousePressEvent(self, event: QMouseEvent) -> None:
        if self._edge_source is not None or event.button() == Qt.MouseButton.RightButton:
            event.accept()
            return
        super().mousePressEvent(event)

    def mouseMoveEvent(self, event: QMouseEvent) -> None:
        if self._edge_source is not None:
            cursor = self.mapToScene(event.position().toPoint())
            self._preview.setLine(QLineF(self._edge_source.scenePos(), cursor))
            event.accept()
            return
        super().mouseMoveEvent(event)

    def mouseReleaseEvent(self, event: QMouseEvent) -> None:
        if self._edge_source is not None and event.button() == Qt.MouseButton.LeftButton:
            source_id = self._edge_source.vertex_id
            self._clear_edge_preview()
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
