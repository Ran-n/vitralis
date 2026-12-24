#!/usr/bin/env python3
"""
Authors: Ran# <ran.hash@proton.me>
Created: 2026/11/13 19:56:03.727418
Revised: 2026/12/24 23:16:20.314017

What the installer leaves in the registry, and what Vitralis does with it. An installation for one user writes
under ``HKEY_CURRENT_USER``, one for all users under ``HKEY_LOCAL_MACHINE``.

- Its entry in Windows's installed apps (Settings → Apps). The installer writes the version once; an in-app
  update swaps the exe without the installer, so at start the packaged exe sets the entry to the version that
  really runs, but only from the folder the installer put it in: a portable copy elsewhere leaves it alone. An
  installation for all users is updated by its installer, which keeps its own entry right.
- The language the installer ran in, which Vitralis starts in until one is picked in Settings.
"""

import logging
import os
import sys
from pathlib import Path

if sys.platform == "win32":
    import winreg

from vitralis.updates.rules import parse_version_or_none

logger = logging.getLogger("vitralis.installed")

INSTALLER_GUID = "AB080C02-6AA8-4842-973A-AA93F9C4E128"
"""The installer's ``AppId`` (the default ``AppId`` of ``packaging/windows/vitralis.iss``). Never change it: Windows
would take a new one for another app, and installing over an old version would leave two entries."""
UNINSTALL_KEY = rf"Software\Microsoft\Windows\CurrentVersion\Uninstall\{{{INSTALLER_GUID}}}_is1"
"""Where Inno Setup registers an install."""
MAJOR_NAMES = ("MajorVersion", "VersionMajor")
MINOR_NAMES = ("MinorVersion", "VersionMinor")
"""Inno Setup writes the version's numbers under both names, as DWORDs, beside ``DisplayVersion``."""
APP_KEY = r"Software\Vitralis"
"""The installer's own key; ``packaging/windows/vitralis.iss`` deletes it on uninstall."""
LANGUAGE_VALUE = "Language"
"""A language as Settings names it (``Galego``, ``日本語``): the one the installer ran in."""


DISPLAY_NAME = "Vitralis"
"""The plain name in the installed apps, never "Vitralis 1.3.0", which an in-app update would leave stale."""


def _same_folder(install_location: str, exe: Path) -> bool:
    """Whether ``exe`` is in the registered folder, ignoring case and trailing separators."""
    try:
        registered = os.path.normcase(str(Path(install_location.rstrip("\\/")).resolve()))
        return registered == os.path.normcase(str(exe.parent.resolve()))
    except OSError:
        return False


def installed_for_all(exe: Path, key_path: str = UNINSTALL_KEY) -> bool:
    """Whether ``exe`` is the copy the installer put here for all users."""
    if sys.platform != "win32":
        return False
    try:
        key = winreg.OpenKey(winreg.HKEY_LOCAL_MACHINE, key_path)
    except FileNotFoundError:
        return False
    except OSError as ex:
        logger.warning("couldn't open the installed-apps entry for all users: %s", ex)
        return False
    try:
        with key:
            location, _ = winreg.QueryValueEx(key, "InstallLocation")
    except OSError as ex:
        logger.warning("the installed-apps entry for all users can't be read: %s", ex)
        return False
    return _same_folder(str(location), exe)


def sync_installed_version(exe: Path, version: str, key_path: str = UNINSTALL_KEY) -> bool:
    """Set the installed-apps entry's version to ``version`` when ``exe`` is the installed one; whether it did.
    No entry (a portable exe) is normal and quiet; a registry failure is logged and tried again next start."""
    try:
        key = winreg.OpenKey(winreg.HKEY_CURRENT_USER, key_path, 0, winreg.KEY_READ | winreg.KEY_SET_VALUE)
    except FileNotFoundError:
        return False
    except OSError as ex:
        logger.warning("couldn't open the installed-apps entry: %s", ex)
        return False
    with key:
        try:
            location, _ = winreg.QueryValueEx(key, "InstallLocation")
            shown, _ = winreg.QueryValueEx(key, "DisplayVersion")
        except OSError as ex:
            logger.warning("the installed-apps entry can't be read: %s", ex)
            return False
        if not _same_folder(str(location), exe) or shown == version:
            return False
        try:
            winreg.SetValueEx(key, "DisplayName", 0, winreg.REG_SZ, DISPLAY_NAME)
            parsed = parse_version_or_none(version)
            if parsed is not None:
                for name in MAJOR_NAMES:
                    winreg.SetValueEx(key, name, 0, winreg.REG_DWORD, parsed.major)
                for name in MINOR_NAMES:
                    winreg.SetValueEx(key, name, 0, winreg.REG_DWORD, parsed.minor)
            # last: a failure before it leaves the old version shown, so the next start tries again
            winreg.SetValueEx(key, "DisplayVersion", 0, winreg.REG_SZ, version)
        except OSError as ex:
            logger.warning("couldn't set the installed-apps entry to %s: %s", version, ex)
            return False
    logger.info("installed-apps entry: %s -> %s", shown, version)
    return True


def installer_language(key_path: str = APP_KEY) -> str | None:
    """The language the installer ran in, this user's own installation first, or ``None`` (a portable exe, or not on
    Windows). An unreadable key is logged; the caller checks the name is a language it has."""
    if sys.platform != "win32":
        return None
    return _language(winreg.HKEY_CURRENT_USER, key_path) or _language(winreg.HKEY_LOCAL_MACHINE, key_path)


def _language(users: int, key_path: str) -> str | None:
    try:
        with winreg.OpenKey(users, key_path) as key:
            value, kind = winreg.QueryValueEx(key, LANGUAGE_VALUE)
    except FileNotFoundError:
        return None
    except OSError as ex:
        logger.warning("couldn't read the installer's language: %s", ex)
        return None
    if kind != winreg.REG_SZ or not value:
        logger.warning("the installer's language isn't a name: %r", value)
        return None
    return value
