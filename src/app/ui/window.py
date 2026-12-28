from pathlib import Path

from PySide6.QtCore import Qt
from PySide6.QtWidgets import QFileDialog, QMainWindow, QMessageBox, QScrollArea, QSplitter

from .canvas import GraphCanvas
from .generation_dialog import GenerationDialog
from .panels import SidePanel


class MainWindow(QMainWindow):
    def __init__(self) -> None:
        super().__init__()
        self.setWindowTitle("Maxflow")
        self.resize(1100, 700)

        self.panel = SidePanel()
        self.canvas = GraphCanvas()

        sidebar = QScrollArea()
        sidebar.setWidget(self.panel)
        sidebar.setWidgetResizable(True)
        sidebar.setMinimumWidth(
            self.panel.minimumSizeHint().width() + sidebar.verticalScrollBar().sizeHint().width()
        )
        splitter = QSplitter(Qt.Orientation.Horizontal)
        splitter.addWidget(sidebar)
        splitter.addWidget(self.canvas)
        splitter.setChildrenCollapsible(False)
        splitter.setStretchFactor(1, 1)
        self.setCentralWidget(splitter)
        splitter.setSizes([296, self.width() - 296])

    def set_calculating(self, busy: bool) -> None:
        self.canvas.viewport().setUpdatesEnabled(not busy)
        self.canvas.setEnabled(not busy)
        self.panel.set_calculating(busy)

    def choose_import_path(self) -> Path | None:
        filename, _ = QFileDialog.getOpenFileName(self, "Импорт графа", filter="JSON (*.json)")
        return Path(filename) if filename else None

    def show_import_error(self, message: str) -> None:
        QMessageBox.warning(self, "Не удалось открыть граф", message)

    def choose_export_path(self) -> Path | None:
        dialog = QFileDialog(self, "Экспорт графа")
        dialog.setAcceptMode(QFileDialog.AcceptMode.AcceptSave)
        dialog.setNameFilter("JSON (*.json)")
        dialog.setDefaultSuffix("json")
        dialog.selectFile("graph.json")
        path = None
        if dialog.exec():
            path = Path(dialog.selectedFiles()[0])
        dialog.deleteLater()
        return path

    def show_export_error(self, message: str) -> None:
        QMessageBox.warning(self, "Не удалось сохранить граф", message)

    def choose_graph_size(self) -> tuple[int, int] | None:
        dialog = GenerationDialog(self)
        counts = dialog.counts() if dialog.exec() else None
        dialog.deleteLater()
        return counts

    def confirm_clear_graph(self) -> bool:
        dialog = QMessageBox(self)
        dialog.setWindowTitle(self.windowTitle())
        dialog.setIcon(QMessageBox.Icon.Warning)
        dialog.setText("Очистить граф?")
        dialog.setInformativeText(
            "Все вершины, рёбра и результаты расчёта будут удалены. "
            "Отменить это действие нельзя."
        )
        clear = dialog.addButton("Очистить граф", QMessageBox.ButtonRole.DestructiveRole)
        cancel = dialog.addButton("Отмена", QMessageBox.ButtonRole.RejectRole)
        dialog.setDefaultButton(cancel)
        dialog.setEscapeButton(cancel)
        dialog.exec()
        return dialog.clickedButton() is clear
