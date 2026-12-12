from collections.abc import Callable

from PySide6.QtCore import QObject, QPointF, Qt, Slot

from ..document import GraphDocument
from .window import MainWindow


class Controller(QObject):
    def __init__(self, window: MainWindow, document: GraphDocument) -> None:
        super().__init__(window)
        self._window = window
        self._document = document
        window.canvas.vertex_requested.connect(self._add_vertex)
        window.canvas.graph_scene.selectionChanged.connect(
            self._update_properties, Qt.ConnectionType.QueuedConnection
        )
        for view in (window.canvas, window.panel):
            view.source_requested.connect(self._set_source)
            view.sink_requested.connect(self._set_sink)
        self._update_terminals()

    def _add_vertex(self, position: QPointF) -> None:
        vertex_id = self._document.add_vertex()
        self._window.canvas.graph_scene.add_vertex(vertex_id, position)
        self._window.panel.vertex_count.setNum(len(self._document.vertices))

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
            else:
                error = f"Вершины с ID {vertex_id} нет в графе."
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
