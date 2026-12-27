#!/usr/bin/env python3
"""
Authors: Ran# <ran.hash@proton.me>
Created: 2026/12/27 02:52:39.739867
Revised: 2026/12/27 03:35:06.650022

The languages Vitralis speaks, each by its code and its own name, and which of them the system is set to. The
sentences are in ``translations.py``, the control that changes the language in ``language_picker.py``.
"""

from PyQt6.QtCore import QLocale

LANGUAGES: list[tuple[str, str]] = [
    ("gl", "Galego"),
    ("gl-reintegrado", "Galego reintegrado"),
    ("en", "English"),
    ("es", "Español"),
    ("fr", "Français"),
    ("de", "Deutsch"),
    ("pt", "Português"),
    ("zh", "中文"),
    ("ja", "日本語"),
]
"""(code, its own name): the code names the flag (``flags/flag_<code>.svg``), the name is what is saved and shown."""

DEFAULT_LANGUAGE = "English"

CODES: dict[str, str] = {name: code for code, name in LANGUAGES}
"""The code of each language, by its name."""


def first_known(tags: list[str]) -> str | None:
    """The first of the language ``tags`` (``gl-ES``, ``pt_BR``) that Vitralis speaks, by its name; ``None``
    when it speaks none of them."""
    names = dict(LANGUAGES)
    for tag in tags:
        name = names.get(tag.replace("_", "-").split("-")[0].lower())
        if name is not None:
            return name
    return None


def system_language() -> str | None:
    """The language the user's system is set to, or the first of their others that Vitralis speaks."""
    return first_known(QLocale.system().uiLanguages())
