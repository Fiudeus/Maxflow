from PySide6.QtCore import QPoint, QPointF, QRectF, Qt, Signal
from PySide6.QtGui import QBrush, QContextMenuEvent, QMouseEvent, QPainter, QPixmap, QResizeEvent
from PySide6.QtWidgets import QFrame, QGraphicsView, QLabel, QMenu

from flow import Edge

from .items import VertexItem
from .scene import GraphScene


class GraphCanvas(QGraphicsView):
    vertex_requested = Signal(QPointF)
    vertex_removal_requested = Signal(int)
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
        item = self.itemAt(event.pos())
        if item is not None:
            vertex = item.topLevelItem()
            if isinstance(vertex, VertexItem):
                self._show_vertex_menu(vertex, event.globalPos())
                event.accept()
            else:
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

    def _show_vertex_menu(self, vertex: VertexItem, position: QPoint) -> None:
        menu = QMenu()
        is_source = vertex.role == "S"
        is_sink = vertex.role == "T"
        source = menu.addAction("Снять роль истока" if is_source else "Назначить истоком")
        sink = menu.addAction("Снять роль стока" if is_sink else "Назначить стоком")
        source.setEnabled(not is_sink)
        sink.setEnabled(not is_source)
        menu.addSeparator()
        remove = menu.addAction("Удалить вершину")

        action = menu.exec(position)
        if action is source:
            self.source_requested.emit(None if is_source else vertex.vertex_id)
        elif action is sink:
            self.sink_requested.emit(None if is_sink else vertex.vertex_id)
        elif action is remove:
            self.vertex_removal_requested.emit(vertex.vertex_id)

    def mouseDoubleClickEvent(self, event: QMouseEvent) -> None:
        point = event.position().toPoint()
        if event.button() == Qt.MouseButton.LeftButton and self.itemAt(point) is None:
            self.vertex_requested.emit(self.mapToScene(point))
            event.accept()
            return
        super().mouseDoubleClickEvent(event)
