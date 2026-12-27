#!/usr/bin/env python3
"""
Authors: Ran# <ran.hash@proton.me>
Created: 2026/12/27 02:52:39.788622
Revised: 2026/12/27 03:35:06.357858

The one control that changes the UI language, the same wherever it is: a button with the flag of the language in
use that opens a list of them all, each as its flag and its own name. ``LanguagePicker`` shows the flag, the name
and an arrow (Settings); ``FlagPicker`` the flag alone (before Vitralis is unlocked). It only says what was picked:
saving it and speaking it is the window's.
"""

from PyQt6.QtCore import QPoint, QPointF, QSize, Qt, pyqtSignal
from PyQt6.QtGui import QAction, QColor, QPainter, QPen
from PyQt6.QtWidgets import QMenu, QPushButton, QWidget

from vitralis.icons import FLAG_SIZE, flag_icon
from vitralis.languages import CODES, LANGUAGES
from vitralis.styles import LANGUAGE_MENU, flag_btn, language_btn
from vitralis.translations import t

ARROW = QColor(255, 255, 255, 150)
ARROW_HALF_WIDTH = 4
ARROW_RIGHT = 14
"""How far the arrow's middle is from the button's right edge."""
NAME_ROOM = 46
"""What the button needs beside the flag and the name: the arrow and the space around them all."""
IN_USE = "\t✓"
"""Marks the language in use, at the right of its row."""


class FlagPicker(QPushButton):
    """The flag alone. ``picked`` tells the name of the language chosen, never the one already in use."""

    picked = pyqtSignal(str)

    def __init__(self, current: str, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self._current = current
        self.setIconSize(QSize(*FLAG_SIZE))
        self._dress()
        self.menu_list = QMenu(self)
        self.menu_list.setStyleSheet(LANGUAGE_MENU)
        # the press that closes the list ends there: on this button it would open the list again
        self.menu_list.setAttribute(Qt.WidgetAttribute.WA_NoMouseReplay)
        self.rows: dict[str, QAction] = {}
        for code, name in LANGUAGES:
            row = self.menu_list.addAction(flag_icon(code), name)
            row.triggered.connect(lambda _=False, chosen=name: self._pick(chosen))
            self.rows[name] = row
        self.clicked.connect(self.open_list)
        self._show_current()

    def _dress(self) -> None:
        self.setFixedSize(34, 22)
        self.setStyleSheet(flag_btn())

    @property
    def current(self) -> str:
        return self._current

    def open_list(self) -> None:
        """The list under the button, its right edges together, the language in use already pointed at."""
        width = self.menu_list.sizeHint().width()
        self.menu_list.popup(self.mapToGlobal(QPoint(self.width() - width, self.height() + 4)))
        self.menu_list.setActiveAction(self.rows[self._current])

    def _pick(self, name: str) -> None:
        if name == self._current:
            return
        self._current = name
        self._show_current()
        self.picked.emit(name)

    def _show_current(self) -> None:
        self.setIcon(flag_icon(CODES[self._current]))
        for name, row in self.rows.items():
            row.setText(name + IN_USE if name == self._current else name)
        self.retranslate()

    def retranslate(self) -> None:
        """The word for "language" in the one in use: a flag alone says nothing to a screen reader."""
        self.setToolTip(t("Language"))
        self.setAccessibleName(f"{t('Language')}: {self._current}")


class LanguagePicker(FlagPicker):
    """The flag, the language's own name and an arrow, as wide as the longest name needs."""

    def _dress(self) -> None:
        self.setStyleSheet(language_btn())
        self.ensurePolished()
        widest = max(self.fontMetrics().horizontalAdvance(name) for _, name in LANGUAGES)
        self.setFixedSize(widest + FLAG_SIZE[0] + NAME_ROOM, 26)

    def _show_current(self) -> None:
        super()._show_current()
        self.setText(" " + self._current)

    def paintEvent(self, event) -> None:
        super().paintEvent(event)
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        painter.setPen(QPen(ARROW, 1.5))
        middle, half = QPointF(self.width() - ARROW_RIGHT, self.height() / 2 + 2), ARROW_HALF_WIDTH
        painter.drawPolyline([middle + QPointF(-half, -half), middle, middle + QPointF(half, -half)])
        painter.end()
