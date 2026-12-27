#!/usr/bin/env python3
"""
Authors: Ran# <ran.hash@proton.me>
Created: 2026/11/11 11:02:11.558622
Revised: 2026/12/27 03:35:19.336054

The licence window and the settings' License section, as real Qt widgets rendered offscreen: what they say for
each outcome, which buttons work when, and what they look like (pixels of the rendered window).
"""

import datetime as dt
import threading
from pathlib import Path

import pytest
from PyQt6.QtCore import QEvent, QObject, Qt
from PyQt6.QtGui import QColor
from PyQt6.QtTest import QTest
from PyQt6.QtWidgets import QApplication

from tests.licence.fakes import CANONICAL, KEY, FakeLicenceRecord
from tests.qt_support import wait_until
from tests.updates.fakes import FAILED, NOON, TARGET, FakeFeed, MemorySettings, release
from vitralis.licence.messages import PRIVACY, status_message
from vitralis.licence.rules import LicenceKind, LicenceStatus
from vitralis.licence.section import LicenceSection
from vitralis.licence.window import LicenceWindow
from vitralis.translations import _TRANSLATIONS, set_language, t
from vitralis.updates.checker import FailureKind, Installer, InstallKind, InstallState, UpdateChecker
from vitralis.updates.download import Download
from vitralis.updates.notice import UpdateLink, UpdateNotice
from vitralis.updates.rules import ADMINISTRATOR_FAILED, ChecksumMismatch, UpdateCancelled

pytestmark = pytest.mark.ui


@pytest.fixture
def quits():
    return []


class MemoryLanguage:
    """Where the window remembers its language."""

    def __init__(self) -> None:
        self.name = "English"

    def language(self) -> str:
        return self.name

    def set_language(self, lang: str) -> None:
        self.name = lang


@pytest.fixture
def settings(icons):
    return MemoryLanguage()


@pytest.fixture
def make_updates(qapp, tmp_path):
    """An updater on a feed in memory; with ``installs`` it can put a (scripted) download in place."""
    made = []

    def make(feed=None, installs=None, target=TARGET) -> UpdateChecker:
        installer = None
        if installs is not None:
            installer = Installer(tmp_path / "vitralis.exe", installs, swap=lambda *_: None, writable=lambda _: True)
        made.append(UpdateChecker(feed or FakeFeed(), MemorySettings(), "1.3.0", target, lambda: NOON, installer))
        return made[-1]

    yield make
    for checker in made:
        checker.stop()


@pytest.fixture
def updates(make_updates):
    return make_updates()


@pytest.fixture
def window_gate(make_gate, quits, settings, updates):
    windows: list[LicenceWindow] = []

    def prompt(gate):
        windows.append(LicenceWindow(gate, settings, updates, quit_app=lambda: quits.append(True)))
        return windows[-1]

    gate = make_gate(prompt)
    gate.windows = windows
    return gate


def opened(gate) -> LicenceWindow:
    gate.begin()
    return gate.windows[-1]


def test_a_new_computer_sees_the_window_asking_for_a_key(qapp, window_gate):
    window = opened(window_gate)
    assert window.isVisible()
    assert window.message.text() == (
        "Enter your license key to start Vitralis. No key yet? Ask ran.hash@proton.me for one."
    )
    assert window.privacy.text() == PRIVACY
    assert window.key_field.placeholderText() == "BRN-XXXX-XXXX-XXXX-XXXX"
    assert not window.check_button.isVisible()


def test_activate_is_greyed_out_until_the_key_is_well_formed(qapp, window_gate):
    window = opened(window_gate)
    assert not window.activate_button.isEnabled()
    window.key_field.setText("BRN-79YN")
    assert not window.activate_button.isEnabled()
    window.key_field.setText(KEY.lower().replace("-", " "))
    assert window.activate_button.isEnabled()


def test_clicking_activate_unlocks_and_closes_the_window_without_quitting(qapp, window_gate, events, quits):
    window = opened(window_gate)
    window.key_field.setText(KEY)
    QTest.mouseClick(window.activate_button, Qt.MouseButton.LeftButton)
    assert window.activate_button.text() == "Activating…" and not window.key_field.isEnabled()
    wait_until(qapp, lambda: not window_gate.busy)
    assert events.unlocks == 1 and not window.isVisible() and quits == []


def test_enter_in_the_field_activates(qapp, window_gate, events):
    window = opened(window_gate)
    window.key_field.setText(KEY)
    QTest.keyClick(window.key_field, Qt.Key.Key_Return)
    wait_until(qapp, lambda: not window_gate.busy)
    assert events.unlocks == 1


def test_enter_with_a_malformed_key_sends_nothing(qapp, window_gate, server):
    window = opened(window_gate)
    window.key_field.setText("nonsense")
    QTest.keyClick(window.key_field, Qt.Key.Key_Return)
    assert not window_gate.busy and server.calls == []


def test_a_refused_key_says_why_and_the_field_works_again(qapp, window_gate, server):
    server.licences[CANONICAL] = FakeLicenceRecord(revoked=True)
    window = opened(window_gate)
    window.key_field.setText(KEY)
    window.activate_button.click()
    wait_until(qapp, lambda: not window_gate.busy)
    assert window.message.text() == status_message(LicenceStatus(LicenceKind.REVOKED))
    assert window.key_field.isEnabled() and window.activate_button.isEnabled()


def test_a_licence_to_confirm_offers_check_again(qapp, window_gate, activated, clock, events):
    clock.advance(days=31)
    window = opened(window_gate)
    assert window.check_button.isVisible() and window.check_button.text() == "Check again"
    window.check_button.click()
    assert not window.check_button.isEnabled() and window.check_button.text() == "Checking…"
    wait_until(qapp, lambda: not window_gate.busy)
    assert events.unlocks == 1 and not window.isVisible()


def test_a_refused_key_leaves_check_again_offered(qapp, window_gate, activated, clock, server):
    """Regression guard: the button went with the refused key's message, though a check was as possible as
    before."""
    clock.advance(days=31)
    window = opened(window_gate)
    window.key_field.setText("BRN-0000-0000-0000-0000")
    QTest.mouseClick(window.activate_button, Qt.MouseButton.LeftButton)
    wait_until(qapp, lambda: not window_gate.busy)
    assert window.message.text() == status_message(LicenceStatus(LicenceKind.INVALID_KEY))
    assert window.check_button.isVisible() and window.check_button.isEnabled()
    window_gate.refresh()  # the minute's watch: nothing changed, so the message stays and the focus isn't taken
    assert window.message.text() == status_message(LicenceStatus(LicenceKind.INVALID_KEY))


def test_check_again_offline_shows_the_error_under_the_buttons(qapp, window_gate, activated, clock, server):
    clock.advance(days=31)
    server.down = True
    window = opened(window_gate)
    window.check_button.click()
    wait_until(qapp, lambda: not window_gate.busy)
    assert window.isVisible() and window.error_label.isVisible()
    assert window.error_label.text() == status_message(LicenceStatus(LicenceKind.UNREACHABLE))


def test_closing_the_window_while_locked_quits(qapp, window_gate, quits):
    window = opened(window_gate)
    window.close_button.click()
    assert quits == [True]


def test_escape_closes_the_window_and_quits(qapp, window_gate, quits):
    window = opened(window_gate)
    QApplication.setActiveWindow(window)
    window.key_field.setFocus()
    qapp.processEvents()
    QTest.keyClick(window.key_field, Qt.Key.Key_Escape)
    assert quits == [True]


def test_the_window_speaks_the_ui_language(qapp, window_gate):
    set_language("Galego")
    window = opened(window_gate)
    assert window.message.text().startswith("Introduce a túa clave de licenza para iniciar Vitralis.")
    assert window.activate_button.text() == "Activar"


def _pixel(widget, child) -> QColor:
    image = widget.grab().toImage()
    centre = child.mapTo(widget, child.rect().center())
    return image.pixelColor(centre.x(), centre.y())


def test_the_rendered_activate_button_is_dimmed_until_a_key_is_typed(qapp, window_gate):
    window = opened(window_gate)
    window.adjustSize()
    dimmed = _pixel(window, window.activate_button)
    window.key_field.setText(KEY)
    lit = _pixel(window, window.activate_button)
    assert lit.blue() > lit.red() + 60  # the accent blue (#1a5fa8)
    assert dimmed.blue() < lit.blue() - 40  # greyed out when it can't be used


def test_the_rendered_window_has_its_dark_panel(qapp, window_gate):
    window = opened(window_gate)
    image = window.grab().toImage()
    corner_inside = image.pixelColor(12, image.height() // 2)
    assert corner_inside.red() < 40 and corner_inside.alpha() > 200


# --- the settings' License section --------------------------------------------------------------------------


@pytest.fixture
def section(qapp, make_gate):
    def make() -> LicenceSection:
        gate = make_gate()
        gate.begin()
        return LicenceSection(gate)

    return make


def test_settings_show_a_permanent_licence_and_until_when_it_runs_offline(section, activated, clock):
    shown = section()
    assert shown.values["Status"].text() == "Licensed"
    assert shown.values["Valid until"].text() == "Permanent"
    expected = (clock() + dt.timedelta(days=30)).astimezone().strftime("%Y-%m-%d")
    assert shown.values["Works offline until"].text() == expected
    assert "#ffa726" not in shown.values["Works offline until"].styleSheet()


def test_settings_show_a_test_licence_until_its_date(section, server, licence, clock):
    ends = clock() + dt.timedelta(days=100)
    server.licences[CANONICAL] = FakeLicenceRecord(test=True, expires_at=ends)
    assert licence.activate(KEY).licensed
    shown = section()
    assert shown.values["Status"].text() == "Test license"
    assert shown.values["Valid until"].text() == ends.astimezone().strftime("%Y-%m-%d")


def test_settings_highlight_the_offline_date_when_it_is_under_five_days_away(section, activated, clock):
    clock.advance(days=26)
    shown = section()
    assert "#ffa726" in shown.values["Works offline until"].styleSheet()


def test_check_now_is_greyed_out_while_it_runs(qapp, section, activated):
    shown = section()
    assert shown.check_button.text() == "Check now" and shown.check_button.isEnabled()
    shown.check_button.click()
    assert not shown.check_button.isEnabled() and shown.check_button.text() == "Checking…"
    wait_until(qapp, lambda: shown.check_button.isEnabled())


def test_check_now_offline_says_so_in_the_section(qapp, section, activated, server):
    shown = section()
    server.down = True
    shown.check_button.click()
    wait_until(qapp, lambda: shown.check_button.isEnabled())
    assert shown.error_label.text() == status_message(LicenceStatus(LicenceKind.UNREACHABLE))


def test_the_section_relabels_in_another_language(section, activated):
    shown = section()
    set_language("Deutsch")
    shown.retranslate()
    assert shown.values["Status"].text() == "Lizenziert"
    assert shown.values["Valid until"].text() == "Unbefristet"
    assert shown.check_button.text() == t("Check now") == "Jetzt prüfen"


def test_the_window_comes_to_the_front_with_its_message_and_what_was_typed(qapp, window_gate):
    window = opened(window_gate)
    window.key_field.setText("BRN-79YN")
    window.show_error("an error still to be read")
    window.hide()
    window_gate.show_window()
    assert window.isVisible() and window.key_field.text() == "BRN-79YN"
    assert window.error_label.text() == "an error still to be read" and not window.error_label.isHidden()


def test_the_key_fields_menu_speaks_the_ui_language(qapp, window_gate):
    """The key is often pasted with the right button: its menu was Qt's own, in English."""
    from vitralis.widgets import LineEdit

    set_language("Galego")
    window = opened(window_gate)
    assert isinstance(window.key_field, LineEdit)
    menu = window.key_field.edit_menu()
    assert [a.text() for a in menu.actions() if not a.isSeparator()] == [
        "Cortar",
        "Copiar",
        "Pegar",
        "Seleccionar todo",
    ]
    menu.deleteLater()


def test_the_window_shows_the_vitralis_logo_above_the_name(qapp, window_gate):
    from PyQt6.QtWidgets import QLabel

    window = opened(window_gate)
    pictures = [label for label in window.findChildren(QLabel) if label.pixmap() and not label.pixmap().isNull()]
    assert len(pictures) == 1 and pictures[0].pixmap().width() == 72


def test_a_missing_logo_is_logged_and_the_window_is_still_whole(qapp, window_gate, monkeypatch, tmp_path, caplog):
    """Regression guard: a missing logo used to leave a gap with nothing in the log."""
    import logging

    from PyQt6.QtWidgets import QLabel

    monkeypatch.setattr("vitralis.icons.media_base", lambda: tmp_path)
    with caplog.at_level(logging.ERROR, "vitralis.licence.look"):
        window = opened(window_gate)
    assert not [label for label in window.findChildren(QLabel) if label.pixmap() and not label.pixmap().isNull()]
    assert window.key_field.isVisible() and "can't be loaded" in caplog.text


# --- the language, before anything is unlocked --------------------------------------------------------------


def test_the_flag_in_the_corner_changes_every_word_and_is_remembered(qapp, window_gate, settings):
    window = opened(window_gate)
    picker = window.language_picker
    assert picker.text() == "" and picker.current == "English"
    assert picker.geometry().right() < window.close_button.geometry().left()  # beside the ✕, at the right
    assert picker.geometry().left() > window.width() / 2 and picker.y() < 30
    picker.rows["Galego"].trigger()
    galego = _TRANSLATIONS["Galego"]
    assert settings.name == "Galego"
    assert window.message.text() == status_message(window_gate.status()) != ""
    assert window.message.text().startswith("Introduce a túa clave") and window.privacy.text() == galego[PRIVACY]
    assert window.activate_button.text() == galego["Activate"]
    assert window.update_link.button.text() == galego["Check for updates now"]
    assert window.windowTitle() == f"Vitralis — {galego['License']}"
    assert window.close_button.toolTip() == galego["Quit"]


def test_an_error_on_the_window_is_said_again_in_the_language_picked(qapp, window_gate, server):
    """Who can't read what went wrong changes the language to read it."""
    window = opened(window_gate)
    window_gate._report_error(lambda: t("Cancel"))
    assert window.error_label.text() == "Cancel"
    window.language_picker.rows["Deutsch"].trigger()
    assert window.error_label.text() == "Abbrechen" and window.error_label.isVisible()


def test_escape_closes_the_list_of_languages_not_vitralis(qapp, window_gate, quits):
    window = opened(window_gate)
    QTest.mouseClick(window.language_picker, Qt.MouseButton.LeftButton)
    menu = window.language_picker.menu_list
    assert menu.isVisible()
    QTest.keyClick(menu, Qt.Key.Key_Escape)
    assert not menu.isVisible() and window.isVisible() and quits == []


# --- updating while locked ----------------------------------------------------------------------------------


def checked(qapp, updates) -> None:
    updates.check_now()
    wait_until(qapp, lambda: not updates.busy)


def test_a_locked_vitralis_offers_the_new_version_and_restarts_into_it(qapp, make_gate, settings, make_updates, quits):
    held = threading.Event()

    def download(offer, progress, cancel):
        progress(42, 100)
        while not held.wait(0.01):
            if cancel.is_set():
                raise UpdateCancelled("stopped")
        return Download(tmp, "", "")

    tmp = Path("new.exe")
    updates = make_updates(installs=download)
    window = LicenceWindow(make_gate(), settings, updates, quit_app=lambda: quits.append(True))
    window.show()
    notice = window.update_notice
    assert not notice.isVisible()
    before = window.height()
    checked(qapp, updates)
    assert notice.isVisible() and notice.text.text() == "Vitralis 1.4.0 is available."
    assert window.height() > before and notice.button.text() == "Update and restart"
    notice.button.click()
    wait_until(qapp, lambda: "42 %" in notice.text.text())
    assert notice.button.text() == "Cancel"
    notice.button.click()
    wait_until(qapp, lambda: notice.button.text() == "Update and restart")
    assert quits == []
    held.set()
    notice.button.click()
    wait_until(qapp, lambda: quits == [True])
    window.dismiss()


def test_an_update_that_fails_is_said_on_the_licence_window(qapp, make_gate, settings, make_updates):
    def download(offer, progress, cancel):
        raise ChecksumMismatch("changed")

    updates = make_updates(installs=download)
    window = LicenceWindow(make_gate(), settings, updates, quit_app=lambda: None)
    window.show()
    checked(qapp, updates)
    window.update_notice.button.click()
    wait_until(qapp, lambda: window.update_notice.failure.isVisible())
    assert "didn't match its checksum" in window.update_notice.failure.text()
    assert window.update_notice.button.isEnabled()  # to try again
    window.dismiss()


def test_the_link_checks_at_once_and_says_what_it_found(qapp, make_gate, settings, make_updates):
    feed = FakeFeed(release("1.3.0"))
    updates = make_updates(feed)
    window = LicenceWindow(make_gate(), settings, updates, quit_app=lambda: None)
    window.show()
    link = window.update_link
    assert link.button.text() == "Check for updates now" and not link.result.isVisible()
    feed.gate.clear()
    link.button.click()
    assert link.button.text() == "Checking…" and not link.button.isEnabled()
    feed.gate.set()
    wait_until(qapp, lambda: not updates.busy)
    assert link.result.text() == "Vitralis is up to date (checked 12:34)." and not window.update_notice.isVisible()
    feed.answer = FAILED
    checked(qapp, updates)
    assert link.result.text().startswith("Couldn't check for updates: GitHub")
    window.dismiss()


def test_a_build_from_source_shows_nothing_of_updates_on_the_licence_window(qapp, make_gate, settings, make_updates):
    window = LicenceWindow(make_gate(), settings, make_updates(target=None), quit_app=lambda: None)
    window.show()
    assert not window.update_link.isVisible() and not window.update_notice.isVisible()
    window.dismiss()


def test_the_window_grows_with_a_longer_result(qapp, make_gate, settings, make_updates):
    """Regression guard: it kept its height, and squeezed the reasons of a failed check."""
    feed = FakeFeed(release("1.3.0"))
    updates = make_updates(feed)
    window = LicenceWindow(make_gate(), settings, updates, quit_app=lambda: None)
    window.show()
    checked(qapp, updates)
    before = window.height()
    feed.answer = FAILED
    checked(qapp, updates)
    result = window.update_link.result
    assert window.height() > before and result.height() >= result.heightForWidth(result.width())
    window.dismiss()


def test_an_update_that_didnt_go_through_before_this_start_is_said_while_locked(
    qapp, make_gate, settings, make_updates
):
    """Regression guard: only the tray said so, which isn't there until Vitralis is unlocked."""
    updates = make_updates()
    updates.show_failed(
        InstallState(
            InstallKind.FAILED,
            "1.4.0",
            failure=FailureKind.NOT_REPLACED,
            detail=ADMINISTRATOR_FAILED,
            path="vitralis.exe",
            page_url="https://example.com/v1.4.0",
        )
    )
    window = LicenceWindow(make_gate(), settings, updates, quit_app=lambda: None)
    window.show()
    notice = window.update_notice
    assert notice.isVisible() and "the administrator step couldn't replace it" in notice.failure.text()
    assert "https://example.com/v1.4.0" in notice.failure.text() and not notice.text.isVisible()
    checked(qapp, updates)  # the offer comes back beside the reason
    assert notice.text.text() == "Vitralis 1.4.0 is available." and notice.failure.isVisible()
    window.dismiss()


def test_nothing_of_updates_is_ever_a_window_of_its_own(qapp, make_gate, settings, make_updates):
    """Regression guard: made without a parent and shown, they flashed as windows before the licence window."""
    updates = make_updates()
    checked(qapp, updates)
    alone = []

    class Watch(QObject):
        def eventFilter(self, watched, event) -> bool:
            if event.type() == QEvent.Type.Show and isinstance(watched, UpdateNotice | UpdateLink):
                alone.append(watched.isWindow())
            return False

    watch = Watch()
    qapp.installEventFilter(watch)
    window = LicenceWindow(make_gate(), settings, updates, quit_app=lambda: None)
    window.show()
    qapp.removeEventFilter(watch)
    assert alone and not any(alone)
    window.dismiss()
