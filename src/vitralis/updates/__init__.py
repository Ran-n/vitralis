#!/usr/bin/env python3
"""
Authors: Ran# <ran.hash@proton.me>
Created: 2026/11/13 09:10:57.610048
Revised: 2026/12/27 03:35:12.067155

Vitralis's updater: at every start and then once an hour it asks GitHub and GitLab for the latest release and, when
that is newer, says so (a dot on the toolbar's Settings button, one tray message, Settings → Updates; on the licence
window while Vitralis is locked). In the packaged release exe, **Update and restart** proves the release (its BLAKE3
checksum and an Ed25519 signature by Vitralis's release key) before downloading it, puts it at the running exe's path
and starts it; a copy installed for all users runs the release's setup instead (``SETUP``). A build from source asks
nobody. Layout: ``rules`` (no I/O), ``target`` (which build, which file names), ``signature``, the adapters ``http``,
``sources``, ``check`` and ``download``, ``install`` (a copy that replaces itself), ``setup`` and ``elevation`` (one
its setup replaces), and the Qt side in ``checker``, ``section`` (Settings) and ``notice`` (the licence window).
"""

import logging
import os
import sys
from collections.abc import Callable
from dataclasses import dataclass
from pathlib import Path

import httpx

from vitralis.net import secure_client
from vitralis.updates.check import ask_all
from vitralis.updates.checker import Installer, UpdateChecker, UpdateSettings
from vitralis.updates.download import Download, download_offer
from vitralis.updates.install import can_write, replace_and_start
from vitralis.updates.rules import Version
from vitralis.updates.setup import run_setup
from vitralis.updates.signature import release_keys
from vitralis.updates.sources import default_sources
from vitralis.updates.target import (
    DIR_VARIABLE,
    SOURCES_VARIABLE,
    asset_name,
    installer_name,
    is_packaged,
    override,
    release_target,
)
from vitralis.version import app_version

logger = logging.getLogger("vitralis.updates")

UPDATES_DIR = "updates"


def download_dir() -> Path:
    """Where downloads go: ``%LOCALAPPDATA%\\Vitralis\\updates``, a cache that never roams with the profile."""
    given = override(DIR_VARIABLE)
    if given:
        return Path(given)
    return Path(os.getenv("LOCALAPPDATA", Path.home())) / "Vitralis" / UPDATES_DIR


def legacy_download_dir(data_dir: Path) -> Path:
    """Where Vitralis 1.3 kept a downloaded update, tidied once."""
    return data_dir / UPDATES_DIR


@dataclass(frozen=True, slots=True)
class UpdateParts:
    checker: UpdateChecker
    http: httpx.Client
    """Closed at shutdown, once ``UpdateChecker.stop`` has stopped the download that uses it."""

    def close(self) -> None:
        """Close the connection, unless a request is still under way on a worker thread (a stalled network):
        closing it under the request would only make that thread fail noisily; it ends with the process."""
        if self.checker.working:
            logger.warning("an update request is still under way: its connection ends with the process")
            return
        self.http.close()


@dataclass(frozen=True, slots=True)
class Route:
    """How a kind of copy updates: with which release file, and what is done with it."""

    asset: Callable[[Version, str], str]
    swap: Callable[[Path, Download, str, int], None]
    writable: Callable[[Path], bool]


OWN_EXE = Route(asset_name, replace_and_start, can_write)
"""A portable exe, or a copy installed for one user: it replaces itself."""
SETUP = Route(installer_name, run_setup, lambda _folder: True)
"""A copy installed for all users: the release's setup replaces it, with an administrator's permission."""


def build_updates(settings: UpdateSettings, route: Route = OWN_EXE) -> UpdateParts:
    http = secure_client()
    sources = default_sources(http)
    target = release_target()
    allow_http = override(SOURCES_VARIABLE) is not None
    keys = release_keys()
    folder = download_dir()

    def download(offer, progress, cancel) -> Download:
        return download_offer(http, offer, folder, progress, cancel, keys, allow_http)

    installer = None
    if is_packaged() and target is not None:
        installer = Installer(Path(sys.executable), download, route.swap, route.writable, route.asset)
    checker = UpdateChecker(lambda: ask_all(sources), settings, app_version(), target, installer=installer)
    return UpdateParts(checker, http)
