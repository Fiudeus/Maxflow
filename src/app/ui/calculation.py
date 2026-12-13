from collections.abc import Iterator
from time import perf_counter

from PySide6.QtCore import QObject, QTimer, Signal

from ..document import GraphDocument
from .scene import GraphScene


class CalculationRunner(QObject):
    """Return control to Qt between batches of path searches and edge updates."""

    SLICE_SECONDS = 0.008
    updating = Signal()
    finished = Signal(object)
    failed = Signal(str)

    def __init__(self, parent: QObject) -> None:
        super().__init__(parent)
        self._work: Iterator[None] | None = None
        self._timer = QTimer(self)
        self._timer.timeout.connect(self._advance)

    def start(self, document: GraphDocument, scene: GraphScene) -> None:
        if self._timer.isActive():
            return
        self._work = self._calculate(document, scene)
        self._timer.start(0)

    def stop(self) -> None:
        self._timer.stop()
        self._work = None

    def _calculate(self, document: GraphDocument, scene: GraphScene) -> Iterator[None]:
        while document.step() is not None:
            yield

        result = document.result()
        if result is None:
            raise RuntimeError("Calculation was reset")
        self.updating.emit()
        yield
        for edge_id, flow in result.edge_flows.items():
            scene.show_flow(edge_id, flow)
            yield

        self.stop()
        self.finished.emit(result)

    def _advance(self) -> None:
        work = self._work
        if work is None:
            return
        deadline = perf_counter() + self.SLICE_SECONDS
        try:
            for _ in work:
                if self._work is not work or perf_counter() >= deadline:
                    return
        except Exception as error:
            self.stop()
            self.failed.emit(str(error))
