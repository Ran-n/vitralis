#!/usr/bin/env python3
"""
Authors: Ran# <ran.hash@proton.me>
Created: 2026/12/27 02:52:39.838336
Revised: 2026/12/27 03:35:19.092041

Updating from a window that stands in front of everything else, the licence window: ``UpdateNotice``, the offered
version with **Update and restart**, the download's progress and **Cancel**; and ``UpdateLink``, **Check for updates
now** with what the check came to. There is no switch and no skipping here: they are in Settings (``section.py``),
which nobody can open from there. A build from source shows neither.
"""

from collections.abc import Callable

from PyQt6.QtCore import Qt, pyqtSignal
from PyQt6.QtWidgets import QLabel, QPushButton, QVBoxLayout, QWidget

from vitralis.styles import accent_btn, link_btn
from vitralis.translations import t
from vitralis.updates.checker import InstallKind, UpdateChecker, UpdateStatus
from vitralis.updates.messages import CANCEL, CHECK_LINK, UPDATE, error_line, install_line, out_message, result_line

_TEXT = "color: rgba(255,255,255,220); font-size: 12px; background: transparent;"
_ERROR = "color: #ff8a65; font-size: 11px; background: transparent;"
_RESULT = "color: rgba(255,255,255,140); font-size: 10px; background: transparent;"
_BOX = (
    "QWidget#update_notice { background: rgba(224,112,32,36); border: 1px solid rgba(224,112,32,130);"
    "border-radius: 6px; }"
)


def _line(style: str) -> QLabel:
    label = QLabel()
    label.setWordWrap(True)
    label.setAlignment(Qt.AlignmentFlag.AlignCenter)
    label.setStyleSheet(style)
    return label


class UpdateNotice(QWidget):
    """The offer, while there is one, and why the last update didn't go through."""

    resized = pyqtSignal()
    """What it says changed, and with it the room it needs."""

    def __init__(self, updates: UpdateChecker, quit_app: Callable[[], None], parent: QWidget) -> None:
        super().__init__(parent)  # from the start: shown without one, it would be a window of its own
        self._updates = updates
        self._quit_app = quit_app
        self.setObjectName("update_notice")
        self.setAttribute(Qt.WidgetAttribute.WA_StyledBackground)
        self.setStyleSheet(_BOX)
        layout = QVBoxLayout(self)
        layout.setContentsMargins(12, 10, 12, 10)
        layout.setSpacing(8)
        self.text = _line(_TEXT)
        self.failure = _line(_ERROR)
        self.failure.setTextInteractionFlags(Qt.TextInteractionFlag.TextSelectableByMouse)
        self.button = QPushButton()
        self.button.setFixedHeight(28)
        self.button.setStyleSheet(accent_btn())
        self.button.clicked.connect(self._install)
        for widget in (self.text, self.failure, self.button):
            layout.addWidget(widget)
        updates.changed.connect(self.show_status)
        self.retranslate()

    def retranslate(self) -> None:
        self.show_status(self._updates.status)

    def show_status(self, status: UpdateStatus) -> None:
        install = status.install
        failed = install.kind is InstallKind.FAILED
        under_way = install.kind in (InstallKind.DOWNLOADING, InstallKind.REPLACING)
        offered = out_message(status) if status.offer is not None else ""
        self.text.setText(install_line(install) if under_way else offered)
        self.text.setVisible(bool(self.text.text()))
        self.failure.setText(install_line(install) if failed else "")
        self.failure.setVisible(failed)
        downloading = install.kind is InstallKind.DOWNLOADING
        self.button.setText(t(CANCEL) if downloading else t(UPDATE))
        self.button.setEnabled(install.kind is not InstallKind.REPLACING)
        self.button.setVisible(under_way or status.can_install)
        self.setVisible(under_way or failed or status.offer is not None)
        self.resized.emit()

    def _install(self) -> None:
        if self._updates.status.install.kind is InstallKind.DOWNLOADING:
            self._updates.cancel()
        else:
            self._updates.install(self._quit_app)


class UpdateLink(QWidget):
    """**Check for updates now**, and under it what the last check came to."""

    resized = pyqtSignal()

    def __init__(self, updates: UpdateChecker, parent: QWidget) -> None:
        super().__init__(parent)
        self._updates = updates
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(4)
        self.button = QPushButton()
        self.button.setStyleSheet(link_btn())
        self.button.setCursor(Qt.CursorShape.PointingHandCursor)
        self.button.clicked.connect(updates.check_now)
        layout.addWidget(self.button, alignment=Qt.AlignmentFlag.AlignCenter)
        self.result = _line(_RESULT)
        layout.addWidget(self.result)
        self.setVisible(not updates.is_source_build)
        updates.changed.connect(self._show)
        updates.busy_changed.connect(self._show_busy)
        self.retranslate()

    def retranslate(self) -> None:
        self._show(self._updates.status)
        self._show_busy(self._updates.busy)

    def _show(self, status: UpdateStatus) -> None:
        self.result.setText(error_line(status) or result_line(status))
        self.result.setVisible(bool(self.result.text()))
        self.resized.emit()

    def _show_busy(self, busy: bool) -> None:
        self.button.setText(t("Checking…") if busy else t(CHECK_LINK))
        self.button.setEnabled(not busy)
