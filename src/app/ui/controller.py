from collections.abc import Callable

from PySide6.QtCore import QObject, QPointF, Qt, Slot

from ..document import GraphDocument
from .window import MainWindow


class Controller(QObject):
    MAX_ID_DIGITS_IN_ERROR = 20

    def __init__(self, window: MainWindow, document: GraphDocument) -> None:
        super().__init__(window)
        self._window = window
        window.panel.clear_graph_requested.connect(self._clear_graph)
        window.panel.invalid_id.connect(self._update_terminals)
        window.canvas.vertex_requested.connect(self._add_vertex)
        window.canvas.vertex_removal_requested.connect(self._remove_vertex)
        window.canvas.graph_scene.selectionChanged.connect(
            self._update_properties, Qt.ConnectionType.QueuedConnection
        )
        for view in (window.canvas, window.panel):
            view.source_requested.connect(self._set_source)
            view.sink_requested.connect(self._set_sink)
        self.replace_document(document)

    def _clear_graph(self) -> None:
        if self._document.vertex_count > 0 and self._window.confirm_clear_graph():
            self.replace_document(GraphDocument())

    def replace_document(self, document: GraphDocument) -> None:
        self._document = document
        self._window.canvas.reset_graph(document.vertices, document.edges)
        self._update_graph_info()
        self._update_terminals()
        self._update_properties()

    def _add_vertex(self, position: QPointF) -> None:
        vertex_id = self._document.add_vertex()
        self._window.canvas.graph_scene.add_vertex(vertex_id, position)
        self._update_terminals()
        self._update_graph_info()

    def _remove_vertex(self, vertex_id: int) -> None:
        self._document.remove_vertex(vertex_id)
        self._window.canvas.graph_scene.remove_vertex(vertex_id)
        self._update_terminals()
        self._update_graph_info()

    def _update_graph_info(self) -> None:
        vertices = self._document.vertex_count
        self._window.panel.show_counts(vertices, self._document.edge_count)
        self._window.canvas.show_empty_hint(vertices == 0)

    def _set_source(self, vertex_id: int | None) -> None:
        self._set_terminal(self._document.set_source, vertex_id, self._document.sink)

    def _set_sink(self, vertex_id: int | None) -> None:
        self._set_terminal(self._document.set_sink, vertex_id, self._document.source)

    def _set_terminal(
        self, assign: Callable[[int | None], None], vertex_id: int | None, other: int | None
    ) -> None:
        try:
            assign(vertex_id)
        except ValueError:
            if vertex_id == other:
                error = "Исток и сток должны быть разными вершинами."
            elif len(str(vertex_id)) <= self.MAX_ID_DIGITS_IN_ERROR:
                error = f"Вершины с ID {vertex_id} нет в графе."
            else:
                error = "Вершины с таким ID нет в графе."
            self._update_terminals(error)
        else:
            self._update_terminals()

    def _update_terminals(self, error: str = "") -> None:
        source = self._document.source
        sink = self._document.sink
        self._window.panel.show_terminals(source, sink, error)
        self._window.canvas.graph_scene.show_terminals(source, sink)

    @Slot()
    def _update_properties(self) -> None:
        selected = self._window.canvas.graph_scene.selectedItems()
        self._window.panel.show_selection([vertex.vertex_id for vertex in selected])
