#!/usr/bin/env python3
"""
Authors: Ran# <ran.hash@proton.me>
Created: 2026/04/28 15:57:03.794151
Revised: 2026/12/27 03:35:05.611307

Starts Vitralis behind its licence: the licence window first when no key is active on this computer, the
overlay (``Session``) once the licence holds, and back to the licence window if it stops holding.
"""

import argparse
import ctypes
import logging
import signal
import sys
import threading
from logging.handlers import RotatingFileHandler
from pathlib import Path

from PyQt6.QtCore import QPoint, QTimer
from PyQt6.QtGui import QScreen
from PyQt6.QtWidgets import QApplication, QSystemTrayIcon

from vitralis.canvas import Canvas, DrawCapture
from vitralis.icons import init_icons_dir
from vitralis.installed import installed_for_all, sync_installed_version
from vitralis.licence import build_licence
from vitralis.licence.gate import LicenceGate
from vitralis.licence.window import LicenceWindow
from vitralis.persistence import (
    DATA_DIR,
    FLUSH_SECONDS,
    flush_writes,
    load_strokes_for,
    retry_failed_writes,
    strokes_unreadable,
    unsaved_files,
)
from vitralis.settings import SettingsManager, save_held_settings, settings_unreadable
from vitralis.single_instance import SingleInstance, mark_for_everyone, mark_running, wait_for_turn
from vitralis.toolbar import Toolbar
from vitralis.translations import set_language, t
from vitralis.tray import make_app_icon, make_tray_icon
from vitralis.updates import OWN_EXE, SETUP, build_updates, download_dir, legacy_download_dir
from vitralis.updates.checker import FailureKind, InstallKind, InstallState, UpdateChecker, UpdateStatus
from vitralis.updates.install import clean_leftovers, wait_for_exit
from vitralis.updates.messages import install_line, out_message, updated_message
from vitralis.updates.rules import ADMINISTRATOR_FAILED, Version
from vitralis.updates.setup import Note, delete_setup, take_note
from vitralis.updates.target import is_packaged
from vitralis.version import app_version

logger = logging.getLogger("vitralis.app")

NOT_SAVED = (
    "Vitralis couldn't save its drawings or settings. Close any program that may be using them: "
    "Vitralis keeps trying while it runs."
)
SAVE_WATCH_MS = 30_000
"""How often a save the disk refused is tried again, and the first one said."""
NOT_SAVING = (
    "Vitralis couldn't read its saved drawings or settings, so changes aren't being saved. "
    "Close any program that may be using them, then restart Vitralis."
)

APP_USER_MODEL_ID = "ran.vitralis"
"""What Windows groups Vitralis's windows and tray messages under."""
TOOLBAR_MARGIN = 20
"""Where the toolbar first shows: this far from the primary screen's top-left corner."""
SIGNAL_POLL_MS = 200
"""How often Qt's event loop lets Python run, so Ctrl+C and a termination signal are noticed."""


class Session:
    """The overlay on every screen, the toolbar and the tray icon: everything that only runs while licensed."""

    def __init__(
        self,
        app: QApplication,
        updates: UpdateChecker | None = None,
        updated: bool = False,
        failed_update: InstallState | None = None,
    ) -> None:
        self._app = app
        self._gate: LicenceGate | None = None
        self._updates = updates
        self._announce_updated = updated
        """This start follows an in-app update: say "Updated to {version}" once."""
        self._failed_update = failed_update
        """The update before this start didn't go through: say why once."""
        self._announced: set[Version] = set()
        """Versions the tray already told of during this run, so an hourly re-check doesn't nag."""
        self._tray_says_update = False
        self.canvases: list[Canvas] = []
        self.captures: list[DrawCapture] = []
        self.toolbar: Toolbar | None = None
        self._watched: list[QScreen] = []
        self._tray: QSystemTrayIcon | None = None
        self._told_unsaved = False
        self._told_held = False
        self._save_watch = QTimer(app)
        self._save_watch.timeout.connect(self._watch_saves)

    def attach(self, gate: LicenceGate) -> None:
        self._gate = gate

    @property
    def running(self) -> bool:
        return self.toolbar is not None

    def start(self) -> None:
        if self.running:
            return
        self._build_overlay()
        toolbar = Toolbar(self.canvases, self.captures, licence=self._gate, updates=self._updates)
        primary = self._app.primaryScreen().geometry()
        toolbar.place(QPoint(primary.x() + TOOLBAR_MARGIN, primary.y() + TOOLBAR_MARGIN))
        toolbar.show()
        self.toolbar = toolbar
        self._tray = make_tray_icon(self._app, toolbar)
        self._tray.messageClicked.connect(self._on_message_clicked)
        toolbar.language_changed.connect(self._tray.retranslate)
        self._app.screenAdded.connect(self._on_screens_changed)
        self._app.screenRemoved.connect(self._on_screens_changed)
        if self._announce_updated:
            self._announce_updated = False
            self._show_message(updated_message(app_version()), about_update=False)
        if self._failed_update is not None:
            self._warn(install_line(self._failed_update))
            self._failed_update = None
        if strokes_unreadable() or settings_unreadable():  # said, not only logged: the user would lose work
            self._warn(NOT_SAVING)
        self._told_unsaved = False
        self._told_held = strokes_unreadable() or settings_unreadable()  # just said, when so
        self._save_watch.start(SAVE_WATCH_MS)
        if self._updates is not None:
            self._updates.changed.connect(self._on_update_status)
            self._on_update_status(self._updates.status)  # found while locked, before there was a tray to say it
        logger.info("overlay started on %d screen(s)", len(self.canvases))

    def _stop_active(self) -> None:
        if self.toolbar is not None:
            self.toolbar.stop_modes()

    def _build_overlay(self) -> None:
        """A canvas and a capture on every screen, into the lists the toolbar works on."""
        for screen in self._app.screens():
            geo = screen.geometry()
            canvas = Canvas(geo)
            canvas.load(load_strokes_for(geo))
            canvas.show()
            capture = DrawCapture(canvas, geo, stop_active=self._stop_active)
            self.canvases.append(canvas)
            self.captures.append(capture)
            screen.geometryChanged.connect(self._on_screens_changed)
            self._watched.append(screen)

    def _close_overlay(self) -> None:
        for screen in self._watched:
            try:
                screen.geometryChanged.disconnect(self._on_screens_changed)
            except (TypeError, RuntimeError):  # the screen is gone, and its connections with it
                logger.debug("a removed screen was already disconnected")
        self._watched.clear()
        for widget in (*self.captures, *self.canvases):
            widget.close()
            widget.deleteLater()
        self.captures.clear()
        self.canvases.clear()

    def _on_screens_changed(self, *_) -> None:
        """A monitor was plugged in, unplugged, moved or resized: cover the screens as they are now. Strokes are
        saved per screen as they are drawn, so each screen gets its own back."""
        if not self.running:
            return
        self.toolbar.stop_modes()
        self._close_overlay()
        self._build_overlay()
        self.toolbar.sync_canvases()
        logger.info("the screens changed: overlay rebuilt on %d screen(s)", len(self.canvases))

    def show_toolbar(self) -> None:
        """Bring the toolbar to the front (another start of Vitralis asked for it); nothing while locked."""
        if self.toolbar is not None:
            self.toolbar.show_toolbar()

    def _warn(self, sentence: str) -> None:
        self._tray_says_update = False
        self._tray.showMessage("Vitralis", t(sentence), QSystemTrayIcon.MessageIcon.Warning)

    def _watch_saves(self) -> None:
        """Say once, when it first happens, that the disk refused a save, and go on trying it."""
        # settings changed while their file couldn't be read: written once it can be, and said once until then
        held = not save_held_settings()
        if held and not self._told_held:
            self._warn(NOT_SAVING)
        self._told_held = held
        unsaved = unsaved_files()
        if not unsaved:
            self._told_unsaved = False
            return
        if not self._told_unsaved:
            self._told_unsaved = True
            self._warn(NOT_SAVED)
        retry_failed_writes()

    def _show_message(self, text: str, about_update: bool) -> None:
        self._tray_says_update = about_update
        self._tray.showMessage("Vitralis", text, QSystemTrayIcon.MessageIcon.Information)

    def _on_update_status(self, status: UpdateStatus) -> None:
        """One tray message per newly offered version per run."""
        offer = status.offer
        if offer is None or offer.release.version in self._announced or self._tray is None:
            return
        self._announced.add(offer.release.version)
        self._show_message(out_message(status), about_update=True)

    def _on_message_clicked(self) -> None:
        if self._tray_says_update and self.toolbar is not None:
            self.toolbar.open_settings()

    def stop(self) -> None:
        """Tear everything down: the hotkey and wheel hooks stop with the toolbar; strokes are already saved."""
        if not self.running:
            return
        self._save_watch.stop()
        if self._updates is not None:
            # the checks and a download go on: the licence window shows them while Vitralis is locked
            self._updates.changed.disconnect(self._on_update_status)
        self._app.screenAdded.disconnect(self._on_screens_changed)
        self._app.screenRemoved.disconnect(self._on_screens_changed)
        if self._tray is not None:
            self._tray.close()
            self._tray = None
        self.toolbar.close()  # stops the global hotkey and wheel threads, closes its panels
        self.toolbar.deleteLater()
        self.toolbar = None
        self._close_overlay()
        logger.info("overlay stopped")


LOG_FILE = DATA_DIR / "vitralis.log"
LOG_FORMAT = "%(asctime)s %(levelname)s %(name)s: %(message)s"
QUIET_LOGGERS = ("httpx", "httpcore")
"""Their INFO lines write every request's address, and the licence's carry this computer's activation id."""


def setup_logging() -> None:
    """Log to ``vitralis.log`` in the data folder (the packaged exe has no console), and to the console too
    when there is one."""
    LOG_FILE.parent.mkdir(parents=True, exist_ok=True)  # the first start: nothing made the data folder yet
    handlers: list[logging.Handler] = [
        RotatingFileHandler(LOG_FILE, maxBytes=1_000_000, backupCount=2, encoding="utf-8")
    ]
    if sys.stderr is not None:
        handlers.append(logging.StreamHandler())
    logging.basicConfig(level=logging.INFO, format=LOG_FORMAT, handlers=handlers)
    for name in QUIET_LOGGERS:
        logging.getLogger(name).setLevel(logging.WARNING)


def log_unhandled(kind: type[BaseException], error: BaseException, trace) -> None:
    """``sys.excepthook``: an error nothing caught goes to the log (the packaged exe has no console) and the
    app keeps running, instead of PyQt ending the process without a word."""
    if issubclass(kind, KeyboardInterrupt):
        sys.__excepthook__(kind, error, trace)
        return
    logger.critical("unhandled error", exc_info=(kind, error, trace))


def log_unhandled_in_thread(args: threading.ExceptHookArgs) -> None:
    """``threading.excepthook``: the same for worker threads."""
    name = args.thread.name if args.thread is not None else "?"
    logger.critical("unhandled error in thread %s", name, exc_info=(args.exc_type, args.exc_value, args.exc_traceback))


def install_error_logging() -> None:
    sys.excepthook = log_unhandled
    threading.excepthook = log_unhandled_in_thread


def quit_on_signals(app: QApplication) -> QTimer:
    """Ctrl+C, Ctrl+Break and a termination signal quit through the clean shutdown. Qt's event loop never lets
    Python look at its signals by itself, so the returned timer wakes it up to; keep it alive."""

    def handle(number: int, _frame) -> None:
        logger.info("signal %d: quitting", number)
        app.quit()

    for name in ("SIGINT", "SIGTERM", "SIGBREAK"):
        number = getattr(signal, name, None)
        if number is not None:
            signal.signal(number, handle)
    timer = QTimer(app)
    timer.timeout.connect(lambda: None)
    timer.start(SIGNAL_POLL_MS)
    return timer


def set_app_user_model_id() -> None:
    try:
        ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID(APP_USER_MODEL_ID)
    except (AttributeError, OSError) as ex:  # not Windows, or the shell refused: only the taskbar grouping is lost
        logger.warning("couldn't set the app's taskbar identity: %s", ex)


STD_OUTPUT_HANDLE = -11
INVALID_HANDLE_VALUE = ctypes.c_void_p(-1).value
WAIT_FOR_OLD_SECONDS = 30.0
"""How long a freshly installed version waits for the one that started it to quit."""


def parse_arguments(argv: list[str]) -> tuple[argparse.Namespace, list[str]]:
    """Vitralis's own options (``--version``; ``--updated`` and ``--wait-pid``, given by an in-app update); the
    rest is Qt's."""
    parser = argparse.ArgumentParser(prog="vitralis", add_help=False)
    parser.add_argument("--version", action="store_true", help="print the version and quit")
    parser.add_argument("--updated", metavar="OLD_VERSION", help="this start follows an in-app update")
    parser.add_argument("--wait-pid", type=int, metavar="PID", help="wait for this process to quit first")
    return parser.parse_known_args(argv[1:])


def failed_setup(note: Note | None, current: str) -> InstallState | None:
    """What to say when the setup ``note`` tells of left the old version in place; ``None`` when it went through, or
    there was none."""
    if note is None or note.old_version != current:
        return None
    logger.error("the setup of %s left %s in place", note.new_version, current)
    return InstallState(
        InstallKind.FAILED,
        note.new_version,
        failure=FailureKind.NOT_REPLACED,
        detail=ADMINISTRATOR_FAILED,
        path=sys.executable,
        page_url=note.page_url,
    )


def clean_after_updates(current: str, note: Note | None = None) -> None:
    """In the packaged exe, off the UI thread: delete the previous version (``<exe>.old``), stale downloads and the
    setup ``note`` names, and, when this is the exe installed for one user, show ``current`` in Windows's installed
    apps (its in-app update doesn't run the installer, which wrote the version it installed)."""
    if not is_packaged():
        return
    running = Path(sys.executable)

    def tidy() -> None:
        clean_leftovers(running, download_dir(), legacy_download_dir(DATA_DIR))
        sync_installed_version(running, current)
        if note is not None:
            delete_setup(note, download_dir())

    threading.Thread(target=tidy, name="vitralis-update-cleanup", daemon=True).start()


def print_version() -> None:
    """``Vitralis X.Y.Z`` on standard output. The packaged exe has no console, so Python has no ``sys.stdout``
    there; the handle a caller redirected (``vitralis.exe --version > file``) is written to directly."""
    line = f"Vitralis {app_version()}\n"
    if sys.stdout is not None:
        sys.stdout.write(line)
        sys.stdout.flush()
        return
    try:
        kernel32 = ctypes.windll.kernel32
        handle = kernel32.GetStdHandle(STD_OUTPUT_HANDLE)
        data = line.encode()
        written = ctypes.c_ulong()
        if handle not in (0, INVALID_HANDLE_VALUE):
            kernel32.WriteFile(handle, data, len(data), ctypes.byref(written), None)
    except (AttributeError, OSError) as ex:
        logger.warning("couldn't print the version: %s", ex)


def main() -> None:
    args, qt_args = parse_arguments(sys.argv)
    if args.version:
        print_version()
        sys.exit(0)
    setup_logging()
    install_error_logging()
    # two overlays, two sets of global hooks or two writers of licence.dat must never run at once
    if args.wait_pid is not None and not wait_for_exit(args.wait_pid, WAIT_FOR_OLD_SECONDS):
        logger.error(
            "the previous Vitralis (pid %d) didn't quit within %.0f s: quitting",
            args.wait_pid,
            WAIT_FOR_OLD_SECONDS,
        )
        sys.exit(1)
    if args.updated:
        logger.info("updated from %s to %s", args.updated, app_version())
    set_app_user_model_id()

    init_icons_dir()
    app = QApplication(sys.argv[:1] + qt_args)
    instance = SingleInstance()
    if instance.notify_running():
        logger.info("Vitralis is already running: asked it to show its toolbar")
        sys.exit(0)
    mark = mark_running()
    # held by a Vitralis that didn't answer: one started at the same moment, or one on its way out
    if mark is not None and not mark.first and not wait_for_turn(instance, mark):
        logger.info("another Vitralis started at the same moment: asked it to show its toolbar")
        sys.exit(0)
    instance.listen()
    mark_for_everyone()
    # only now: a second start must never tidy away the update the running Vitralis has downloaded
    note = take_note(download_dir())
    failed_update = failed_setup(note, app_version())
    clean_after_updates(app_version(), note)
    signal_timer = quit_on_signals(app)
    app.setQuitOnLastWindowClosed(False)
    app.setStyleSheet(
        "QToolTip { background: #1e1e26; color: #f0f0f0; border: 1px solid rgba(255,255,255,40);"
        "border-radius: 4px; padding: 4px 6px; font-size: 12px; }"
    )
    app.setWindowIcon(make_app_icon())
    settings = SettingsManager()
    set_language(settings.language())  # the licence window may come before the toolbar

    parts = build_licence(DATA_DIR)
    updates = build_updates(settings, SETUP if installed_for_all(Path(sys.executable)) else OWN_EXE)
    updated = bool(args.updated) or (note is not None and failed_update is None)
    if note is not None and failed_update is None:
        logger.info("the setup updated %s to %s", note.old_version, app_version())
    if failed_update is not None:
        updates.checker.show_failed(failed_update)  # the tray says it too, but only once unlocked
    session = Session(app, updates=updates.checker, updated=updated, failed_update=failed_update)

    def unlock() -> None:
        updates.checker.set_locked(False)  # first: the overlay must not announce a version skipped in Settings
        session.start()

    def lock() -> None:
        session.stop()
        updates.checker.set_locked(True)

    gate = LicenceGate(
        parts.licence,
        parts.checks,
        unlock,
        lock,
        lambda gate: LicenceWindow(gate, settings, updates.checker),
    )
    session.attach(gate)

    def show_running() -> None:
        """Another start of Vitralis: bring up what this one shows, the toolbar or (locked) the licence window."""
        if session.running:
            session.show_toolbar()
        else:
            gate.show_window()

    instance.activated.connect(show_running)

    def _shutdown() -> None:
        signal_timer.stop()
        instance.close()
        session.stop()
        updates.checker.stop()  # the checks and any download, waiting for it to tidy up after itself
        gate.shutdown()
        parts.close(working=gate.working)
        updates.close()
        if not save_held_settings():
            logger.error("quitting without the settings changed in this run saved: their file can't be read")
        if not flush_writes(FLUSH_SECONDS):  # Python still waits for the writer's thread before it exits
            logger.warning("the drawings and settings are still being written after %.0f s", FLUSH_SECONDS)
        for path in unsaved_files():
            logger.error("quitting without %s saved: the disk refused it to the end", path)
        logger.info("Vitralis quit")

    app.aboutToQuit.connect(_shutdown)
    updates.checker.set_locked(True)  # until the licence says otherwise
    gate.begin()
    updates.checker.start()  # locked or not: updating is often the way out of being locked
    sys.exit(app.exec())
