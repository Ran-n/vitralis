#!/usr/bin/env python3
"""
Authors: Ran# <ran.hash@proton.me>
Created: 2026/04/28 15:57:04.270010
Revised: 2026/12/27 03:35:10.016910
"""

from vitralis.models import Tool

BTN_BG = "rgba(255,255,255,12)"
BTN_HOVER = "rgba(255,255,255,26)"
BTN_CHECKED = "#e07020"
BTN_RADIUS = "6px"

FOCUS_RING = "QPushButton:focus { border: 1px solid rgba(255,255,255,110); }"
"""Shows where the keyboard is on a button that says little else."""
LANGUAGE_MENU = (
    "QMenu { background: #1e1e26; color: #f0f0f0; border: 1px solid rgba(255,255,255,40); padding: 4px;"
    "icon-size: 24px; }"
    "QMenu::item { padding: 5px 12px 5px 8px; border-radius: 4px; font-size: 12px; }"
    "QMenu::item:selected { background: rgba(255,255,255,30); color: white; }"
    "QMenu::icon { padding-left: 8px; }"
)

TOOL_ICONS: dict[Tool, tuple[str, str]] = {
    Tool.PEN: ("pen", "Pen"),
    Tool.ERASER: ("eraser", "Eraser"),
    Tool.LINE: ("line", "Line"),
    Tool.ARROW: ("arrow", "Arrow"),
    Tool.RECT: ("rect", "Rectangle"),
    Tool.ELLIPSE: ("ellipse", "Ellipse"),
}
"""Each tool's icon and name. The icon's name is also the end of the tool's shortcut action (``tool_pen``)."""

SIZES = list(range(2, 25))

PALETTE = [
    "#ff3b3b",
    "#ff6b00",
    "#ffa726",
    "#ffd600",
    "#aed581",
    "#00c853",
    "#4db6ac",
    "#00bcd4",
    "#2196f3",
    "#7c4dff",
    "#e040fb",
    "#ff4081",
    "#ef9a9a",
    "#795548",
    "#ffffff",
    "#b0bec5",
    "#90a4ae",
    "#607d8b",
    "#263238",
    "#000000",
]


def base_btn(
    bg: str = BTN_BG,
    hover: str = BTN_HOVER,
    checked: str = BTN_CHECKED,
    radius: str = BTN_RADIUS,
    font_size: int = 15,
) -> str:
    return (
        f"QPushButton {{"
        f"  background: {bg}; color: #f0f0f0; border: none;"
        f"  border-radius: {radius}; font-size: {font_size}px;"
        f"  padding: 0px;"
        f"}}"
        f"QPushButton:hover {{ background: {hover}; }}"
        f"QPushButton:checked {{ background: {checked}; color: white; }}"
        f"QPushButton:pressed {{ background: rgba(255,255,255,40); }}"
        f"QPushButton:disabled {{ background: rgba(255,255,255,12); color: rgba(255,255,255,80); }}"
    )


def accent_btn() -> str:
    return base_btn(bg="#1a5fa8", hover="#2272c3", checked="#e07020")


def danger_btn() -> str:
    return base_btn(bg="rgba(160,30,30,180)", hover="#c03030")


def muted_btn() -> str:
    return base_btn(bg="rgba(255,255,255,7)", hover=BTN_HOVER, font_size=13)


def link_btn() -> str:
    """A button that reads as a link: the thing to do beside the window's own."""
    return (
        "QPushButton { background: transparent; color: #6aa9e9; border: none; font-size: 11px; padding: 2px 4px; }"
        "QPushButton:hover, QPushButton:focus { text-decoration: underline; }"
        "QPushButton:disabled { color: rgba(255,255,255,80); }"
    )


def flag_btn() -> str:
    """The language button that is the flag alone."""
    return muted_btn() + FOCUS_RING


def language_btn() -> str:
    """The language button with the name beside the flag."""
    return muted_btn() + "QPushButton { text-align: left; padding-left: 8px; font-size: 11px; }" + FOCUS_RING


def swatch_style(color: str, selected: bool) -> str:
    if selected:
        return (
            f"QPushButton {{ background: {color}; border: 2px solid white;"
            f"border-radius: 3px; outline: none; }}"
            f"QPushButton:hover {{ border: 2px solid white; }}"
        )
    return (
        f"QPushButton {{ background: {color}; border: 1px solid rgba(255,255,255,40);"
        f"border-radius: 3px; }}"
        f"QPushButton:hover {{ border: 2px solid rgba(255,255,255,180); }}"
    )
