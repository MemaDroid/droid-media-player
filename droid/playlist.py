from __future__ import annotations

import os
import subprocess
from pathlib import Path

from PySide6.QtCore import Qt, Signal
from PySide6.QtGui import QKeySequence, QShortcut
from PySide6.QtWidgets import (
    QHBoxLayout,
    QLabel,
    QListWidget,
    QListWidgetItem,
    QMenu,
    QToolButton,
    QVBoxLayout,
    QWidget,
)

from . import icons
from .utils import is_url


class PlaylistPanel(QWidget):
    play_requested = Signal(str)
    add_files_requested = Signal()
    add_folder_requested = Signal()

    def __init__(self, parent=None) -> None:
        super().__init__(parent)
        self.setObjectName("PlaylistPanel")
        self.setFixedWidth(300)

        root = QVBoxLayout(self)
        root.setContentsMargins(10, 10, 10, 10)
        root.setSpacing(8)

        header = QHBoxLayout()
        title = QLabel("Плейлист")
        title.setObjectName("PlaylistHeader")
        self.count_label = QLabel("0 файлов")
        self.count_label.setObjectName("PlaylistCount")
        header.addWidget(title)
        header.addStretch(1)
        header.addWidget(self.count_label)
        root.addLayout(header)

        self.list = QListWidget()
        self.list.setAlternatingRowColors(False)
        self.list.setContextMenuPolicy(Qt.CustomContextMenu)
        self.list.customContextMenuRequested.connect(self._context_menu)
        self.list.itemDoubleClicked.connect(
            lambda item: self.play_requested.emit(item.data(Qt.UserRole))
        )
        root.addWidget(self.list, 1)

        buttons = QHBoxLayout()
        buttons.setSpacing(4)
        self.btn_add = self._tool_button("plus", "Добавить файлы (Ctrl+O)")
        self.btn_add.clicked.connect(self.add_files_requested)
        self.btn_folder = self._tool_button("folder", "Добавить папку")
        self.btn_folder.clicked.connect(self.add_folder_requested)
        self.btn_remove = self._tool_button("trash", "Убрать выбранное (Del)")
        self.btn_remove.clicked.connect(self.remove_selected)
        buttons.addWidget(self.btn_add)
        buttons.addWidget(self.btn_folder)
        buttons.addStretch(1)
        buttons.addWidget(self.btn_remove)
        root.addLayout(buttons)

        QShortcut(QKeySequence(Qt.Key_Delete), self.list, self.remove_selected)

    def _tool_button(self, icon_name: str, tooltip: str) -> QToolButton:
        btn = QToolButton()
        btn.setIcon(icons.icon(icon_name))
        btn.setToolTip(tooltip)
        btn.setCursor(Qt.PointingHandCursor)
        return btn

    # ---------- данные ----------

    def paths(self) -> list[str]:
        return [self.list.item(i).data(Qt.UserRole) for i in range(self.list.count())]

    def add_paths(self, paths: list[str]) -> list[str]:
        existing = set(self.paths())
        added = []
        for path in paths:
            if path in existing:
                continue
            existing.add(path)
            name = path if is_url(path) else Path(path).stem
            item = QListWidgetItem(name)
            item.setData(Qt.UserRole, path)
            item.setToolTip(path)
            self.list.addItem(item)
            added.append(path)
        self._update_count()
        return added

    def clear(self) -> None:
        self.list.clear()
        self._update_count()

    def remove_selected(self) -> None:
        for item in self.list.selectedItems():
            self.list.takeItem(self.list.row(item))
        self._update_count()

    def set_current(self, path: str | None) -> None:
        play_icon = icons.icon("play", icons.ACCENT, 32)
        for i in range(self.list.count()):
            item = self.list.item(i)
            if item.data(Qt.UserRole) == path:
                item.setIcon(play_icon)
                self.list.setCurrentItem(item)
            else:
                item.setIcon(icons.icon("music", "#3f4759", 32))

    def index_of(self, path: str | None) -> int:
        paths = self.paths()
        return paths.index(path) if path in paths else -1

    def _update_count(self) -> None:
        n = self.list.count()
        self.count_label.setText(f"{n} {_plural(n)}")

    def _context_menu(self, pos) -> None:
        item = self.list.itemAt(pos)
        if item is None:
            return
        path = item.data(Qt.UserRole)
        menu = QMenu(self)
        act_play = menu.addAction(icons.icon("play"), "Воспроизвести")
        act_remove = menu.addAction(icons.icon("trash"), "Убрать из плейлиста")
        act_locate = None
        if not is_url(path):
            act_locate = menu.addAction(icons.icon("folder"), "Показать в папке")
        chosen = menu.exec(self.list.mapToGlobal(pos))
        if chosen is act_play:
            self.play_requested.emit(path)
        elif chosen is act_remove:
            self.list.takeItem(self.list.row(item))
            self._update_count()
        elif act_locate is not None and chosen is act_locate:
            subprocess.Popen(f'explorer /select,"{os.path.normpath(path)}"')


def _plural(n: int) -> str:
    if n % 10 == 1 and n % 100 != 11:
        return "файл"
    if n % 10 in (2, 3, 4) and n % 100 not in (12, 13, 14):
        return "файла"
    return "файлов"
