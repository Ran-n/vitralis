#!/usr/bin/env python3
"""
Authors: Ran# <ran.hash@proton.me>
Created: 2026/12/24 22:36:42.554577
Revised: 2026/12/24 23:16:22.604193

Updating a copy installed for all users: its folder is an administrator's, so the release's own setup replaces it,
run as an administrator once the user agrees (``packaging/windows/vitralis.iss`` is the other half).

The setup waits in the user's folder, where any program of the user could change it, so it is locked first, proven
again through the lock, and kept locked until the setup says it has read and checked itself. Setup's first stage
unpacks the second one into the user's Temp folder (what that leaves open: docs/design-decisions.md, 3), and the
second opens the setup file again: letting go as soon as it had started would leave a moment to swap it. It says it
has read itself with a file in the installed folder, which only an administrator can make.

That folder is also the only one our part of the setup writes in or deletes from: a user's program could turn any
folder of the user into a link to another one, whatever was checked before.

Vitralis then quits. The setup waits for that, installs, and opens it again as the normal user. ``Note`` is what
this version leaves for that next start, which tells from its own version whether the update went through.
"""

import json
import logging
import secrets
import time
from collections.abc import Callable
from dataclasses import asdict, dataclass
from pathlib import Path

from vitralis.updates.download import TEMP_PREFIX, Download, check_proof
from vitralis.updates.elevation import Declined, ElevatedProcess, locked, start_elevated, user_name
from vitralis.updates.rules import ADMINISTRATOR_FAILED, NO_PERMISSION, SwapFailed, UpdateError
from vitralis.updates.signature.hashes import hash_open

logger = logging.getLogger("vitralis.updates.setup")

SILENT = ("/VERYSILENT", "/SUPPRESSMSGBOXES", "/NORESTART", "/ALLUSERS")
LOG_NAME = "vitralis-update.log"
"""The setup's log, in the installed folder: written by an administrator, it must not go where a user's program could
put a link to another file. ``vitralis.iss`` deletes it on uninstall."""
READY_NAME = "vitralis-update-{number}.ready"
"""What ``vitralis.iss`` creates in the installed folder once the setup has checked itself, and deletes at its end."""
READY_PAUSE_SECONDS = 0.1
NOTE_NAME = "setup-update.json"
DELETE_SECONDS = 30.0
"""How long the next start tries to delete the setup, which ends a moment after it opened Vitralis."""

Start = Callable[[Path, list[str], Path], ElevatedProcess]


@dataclass(frozen=True, slots=True)
class Note:
    """An update whose setup was running when Vitralis quit."""

    old_version: str
    new_version: str
    page_url: str
    setup: str


def run_setup(running: Path, new: Download, old_version: str, _pid: int, start: Start = start_elevated) -> None:
    """Have the proven setup ``new`` update the copy ``running`` is in, up to where it waits for Vitralis to quit;
    ``SwapFailed``, with nothing changed, when it doesn't get there."""
    folder = running.parent
    try:
        with locked(new.path) as setup:
            check_proof(new.proof, hash_open(setup.file))
            number = secrets.randbelow(2**31 - 1) + 1
            process = start(setup.path, setup_arguments(folder, number), folder)
            try:
                _wait_until_ready(process, folder / READY_NAME.format(number=number))
            finally:
                process.close()
    except Declined as ex:
        _delete(new.path)
        raise SwapFailed(NO_PERMISSION) from ex
    except (OSError, UpdateError) as ex:
        logger.error("the setup didn't get to install (%s has its log): %s", folder / LOG_NAME, ex)
        _delete(new.path)
        raise SwapFailed(ADMINISTRATOR_FAILED) from ex
    release = new.offer.release
    leave_note(new.path.parent, Note(old_version, str(release.version), release.page_url, str(new.path)))
    logger.info("the setup of %s waits for Vitralis to quit", release.version)


def setup_arguments(folder: Path, number: int) -> list[str]:
    """The setup's command line; ``/UPDATE`` and ``/REOPENFOR`` are ``vitralis.iss``'s own."""
    return [
        *SILENT,
        f"/DIR={folder}",
        f"/LOG={folder / LOG_NAME}",
        f"/UPDATE={number}",
        f"/REOPENFOR={user_name()}",
    ]


def _wait_until_ready(process: ElevatedProcess, ready: Path) -> None:
    """There is no time limit: the setup must stay locked while it may still read itself, and a silent setup
    either gets there or ends."""
    while not ready.exists():
        code = process.wait(READY_PAUSE_SECONDS)
        if code is not None:
            raise OSError(f"it ended with code {code}")


def leave_note(folder: Path, note: Note) -> None:
    try:
        (folder / NOTE_NAME).write_text(json.dumps(asdict(note)), encoding="utf-8")
    except OSError as ex:  # the update goes on; only the next start's message is lost
        logger.warning("couldn't leave the note for the next start: %s", ex)


def take_note(folder: Path) -> Note | None:
    """The note a previous run left, deleted as it is read; ``None`` when there is none, or it can't be read."""
    path = folder / NOTE_NAME
    try:
        text = path.read_text(encoding="utf-8")
        path.unlink()
        fields = json.loads(text)
        return Note(**{name: str(fields[name]) for name in Note.__slots__})
    except FileNotFoundError:
        return None
    except (OSError, ValueError, KeyError, TypeError) as ex:
        logger.warning("the last update's note can't be read: %s", ex)
        return None


def delete_setup(note: Note, folder: Path, seconds: float = DELETE_SECONDS) -> None:
    """Delete the setup ``note`` names, once it has ended, when it is one of the updater's files in ``folder``."""
    path = Path(note.setup)
    if path.parent != folder or not path.name.startswith(TEMP_PREFIX):
        logger.warning("the last update's setup isn't in %s: left alone", folder)
        return
    deadline = time.monotonic() + seconds
    while path.exists() and time.monotonic() < deadline:
        try:
            path.unlink()
        except OSError:  # it still runs
            time.sleep(READY_PAUSE_SECONDS * 5)
    if path.exists():
        logger.warning("couldn't delete %s (a later start tries again)", path)


def _delete(path: Path) -> None:
    try:
        path.unlink(missing_ok=True)
    except OSError as ex:
        logger.warning("couldn't delete %s (a later start tries again): %s", path, ex)
