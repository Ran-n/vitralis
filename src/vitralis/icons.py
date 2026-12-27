#!/usr/bin/env python3
"""
Authors: Ran# <ran.hash@proton.me>
Created: 2026/04/28 15:57:03.995834
Revised: 2026/12/27 03:35:05.957374
"""

import logging
import sys
from pathlib import Path

from PyQt6.QtCore import QRectF, QSize, Qt
from PyQt6.QtGui import QColor, QIcon, QImageReader, QPainter, QPen, QPixmap

logger = logging.getLogger("vitralis.icons")

LOGO_FOLDER = Path("media", "logo")
ICONS_FOLDER = Path("media", "icons")
BUNDLED_FOLDERS = (LOGO_FOLDER, ICONS_FOLDER)
"""Every folder of pictures the app reads, relative to ``media_base()``: the build packs each into the exe."""
APP_LOGO = "icon.png"
"""Vitralis's stained-glass logo: on the toolbar, in About, in the tray and as the exe's icon."""
COMPANY_LOGO = "breren-logo-dark.svg"
"""Breren's original logo, in its own dark-background colours: Vitralis's windows are dark."""

FLAG_SIZE = (24, 16)
"""Every flag's width and height: 3:2, as the drawings are."""
FLAG_RATIOS = (1, 2, 3)
"""The pixels per point a flag is drawn for."""
FLAG_EDGE = QColor(128, 128, 128, 170)

_ICONS_DIR: Path | None = None
_FLAGS_DIR: Path | None = None


def init_icons_dir() -> None:
    global _ICONS_DIR, _FLAGS_DIR
    _ICONS_DIR = media_base() / ICONS_FOLDER
    _FLAGS_DIR = _ICONS_DIR / "flags"


def svg_icon(name: str, size: int = 20) -> QIcon:
    path = _ICONS_DIR / f"{name}.svg"
    px = QPixmap(str(path))
    if not px.isNull():
        px = px.scaled(size, size, Qt.AspectRatioMode.KeepAspectRatio, Qt.TransformationMode.SmoothTransformation)
    icon = QIcon()
    icon.addPixmap(px, QIcon.Mode.Normal)
    # disabled pixmap: same image at 30% opacity to match disabled text alpha
    disabled_px = QPixmap(px.size())
    disabled_px.fill(Qt.GlobalColor.transparent)
    painter = QPainter(disabled_px)
    painter.setOpacity(0.45)
    painter.drawPixmap(0, 0, px)
    painter.end()
    icon.addPixmap(disabled_px, QIcon.Mode.Disabled)
    return icon


def flag_icon(code: str) -> QIcon:
    """The flag of a language, ``FLAG_SIZE`` with a thin edge (a white flag needs one on a light window, a black
    one on a dark window), drawn sharp at every screen scaling."""
    path = _FLAGS_DIR / f"flag_{code}.svg"
    icon = QIcon()
    for ratio in FLAG_RATIOS:
        reader = QImageReader(str(path))
        reader.setScaledSize(QSize(*FLAG_SIZE) * ratio)
        flag = QPixmap.fromImage(reader.read())
        if flag.isNull():
            logger.error("the flag %s can't be loaded: %s", path, reader.errorString())
            return icon
        painter = QPainter(flag)
        painter.setPen(QPen(FLAG_EDGE, ratio))
        inset = ratio / 2
        painter.drawRect(QRectF(flag.rect()).adjusted(inset, inset, -inset, -inset))
        painter.end()
        flag.setDevicePixelRatio(ratio)
        icon.addPixmap(flag)
    return icon


def media_base() -> Path:
    return Path(sys._MEIPASS) if getattr(sys, "frozen", False) else Path(__file__).parent


def logo_path(name: str = APP_LOGO) -> Path:
    """Where a logo is, from source or inside the packaged exe."""
    return media_base() / LOGO_FOLDER / name
