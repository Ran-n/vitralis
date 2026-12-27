#!/usr/bin/env python3
"""
Authors: Ran# <ran.hash@proton.me>
Created: 2026/11/13 09:11:11.023352
Revised: 2026/12/27 03:35:19.899972

``settings.json`` through ``SettingsManager`` (a real file in ``tmp_path``): the update defaults, an old file
without ``"updates"``, values surviving a restart, two managers not undoing each other's changes, and a broken
file falling back to the defaults with a warning.
"""

import json
import logging
import threading

import pytest
from hypothesis import given, settings
from hypothesis import strategies as st

import vitralis.persistence as persistence
import vitralis.settings as settings_module
from vitralis.persistence import DAMAGED_SUFFIX, flush_writes
from vitralis.settings import DEFAULT_SHORTCUTS, SettingsManager


@pytest.fixture
def settings_file(tmp_path, monkeypatch):
    path = tmp_path / "settings.json"
    monkeypatch.setattr(settings_module, "SETTINGS_FILE", path)
    return path


def test_the_update_defaults(settings_file):
    manager = SettingsManager()
    assert manager.update_check() is True and manager.skipped_version() == ""


def test_an_old_file_without_updates_loads_with_the_defaults(settings_file):
    settings_file.write_text(json.dumps({"language": "Deutsch", "shortcuts": {"draw": "q"}}), encoding="utf-8")
    manager = SettingsManager()
    assert manager.language() == "Deutsch" and manager.shortcuts()["draw"] == "q"
    assert manager.update_check() is True and manager.skipped_version() == ""


def test_update_values_survive_a_restart(settings_file):
    manager = SettingsManager()
    manager.set_update_check(False)
    manager.set_skipped_version("1.4.0")
    again = SettingsManager()
    assert again.update_check() is False and again.skipped_version() == "1.4.0"
    saved = json.loads(settings_file.read_text(encoding="utf-8"))["updates"]
    assert saved == {"check_automatically": False, "skipped_version": "1.4.0"}


def test_a_change_is_seen_at_once_and_written_without_waiting_for_the_disk(settings_file, monkeypatch):
    held, release = threading.Event(), threading.Event()
    real = persistence.write_json_atomic

    def slow(path, data, indent=2):
        held.set()
        assert release.wait(5)
        real(path, data, indent)

    monkeypatch.setattr(persistence, "write_json_atomic", slow)
    manager, other = SettingsManager(), SettingsManager()
    manager.set_language("Galego")  # returns although the disk hasn't taken a byte yet
    assert held.wait(5) and not settings_file.exists()
    assert manager.language() == "Galego" == other.language()
    manager.set_skipped_version("1.4.0")  # changed while the first write is still held: written after it
    release.set()
    assert flush_writes(5)
    saved = json.loads(settings_file.read_text(encoding="utf-8"))
    assert saved == {"language": "Galego", "updates": {"skipped_version": "1.4.0"}}


def test_two_managers_dont_undo_each_others_changes(settings_file):
    """Regression guard: the toolbar's manager saving shortcuts used to write back its stale copy of the file,
    which would drop the updater's skipped version."""
    toolbar, updater = SettingsManager(), SettingsManager()
    updater.set_skipped_version("1.4.0")
    toolbar.set_shortcuts({**DEFAULT_SHORTCUTS, "draw": "q"})
    toolbar.set_language("Español")
    fresh = SettingsManager()
    assert fresh.skipped_version() == "1.4.0" and fresh.shortcuts()["draw"] == "q" and fresh.language() == "Español"


@pytest.mark.parametrize("content", ["{not json", "[1, 2]", '{"updates": "yes"}', '{"updates": {"skipped": 7}}'])
def test_a_broken_file_falls_back_to_the_defaults(settings_file, content, caplog):
    settings_file.write_text(content, encoding="utf-8")
    with caplog.at_level(logging.WARNING, "vitralis.settings"):
        manager = SettingsManager()
    assert manager.update_check() is True and manager.skipped_version() == ""
    if content in ("{not json", "[1, 2]"):
        assert caplog.records


@pytest.mark.parametrize("content", ["{not json", "[1, 2]"])
def test_a_damaged_file_is_kept_aside_before_a_change_replaces_it(settings_file, content):
    """Regression guard: the first change wrote a new file over the damaged one, and what it held was gone."""
    settings_file.write_text(content, encoding="utf-8")
    manager = SettingsManager()
    kept = settings_file.with_name(settings_file.name + DAMAGED_SUFFIX)
    assert kept.read_text(encoding="utf-8") == content
    manager.set_skipped_version("1.4.0")
    assert SettingsManager().skipped_version() == "1.4.0"


def hold(monkeypatch, path) -> dict:
    """Make ``path`` unreadable, as while another program holds it, until ``held`` is turned off."""
    state = {"held": True}
    read = type(path).read_bytes

    def read_bytes(self):
        if state["held"] and self == path:
            raise PermissionError("held by another program")
        return read(self)

    monkeypatch.setattr(type(path), "read_bytes", read_bytes)
    return state


def test_a_file_that_cant_be_read_is_never_written_over(settings_file, monkeypatch, caplog):
    """Regression guard: a file held by another program at start counted as empty, and the first change wrote
    the defaults over every saved shortcut, the language and the toolbar's place."""
    SettingsManager().set_language("Deutsch")
    assert flush_writes(5)
    before = settings_file.read_bytes()
    state = hold(monkeypatch, settings_file)
    with caplog.at_level(logging.ERROR, "vitralis.settings"):
        manager = SettingsManager()
        assert manager.skipped_version() == ""  # the defaults, for this run
        manager.set_skipped_version("1.4.0")
        assert flush_writes(5)
    state["held"] = False  # for the test's own look at the file
    assert settings_file.read_bytes() == before
    assert manager.skipped_version() == "1.4.0"  # still holds for this run
    messages = [r.getMessage() for r in caplog.records]
    assert any("leaving the file as it is" in m for m in messages) and any("not saving" in m for m in messages)
    assert not settings_file.with_name(settings_file.name + DAMAGED_SUFFIX).exists()


def test_a_file_held_while_vitralis_runs_doesnt_reset_what_it_knows(settings_file, monkeypatch):
    """Regression guard: every new manager reads the file again, and one made while the file was held emptied
    the table they share: the toolbar came up in English with the default shortcuts."""
    first = SettingsManager()
    first.set_language("Deutsch")
    first.set_shortcuts({**DEFAULT_SHORTCUTS, "draw": "q"})
    assert flush_writes(5)
    state = hold(monkeypatch, settings_file)
    second = SettingsManager()
    assert second.language() == "Deutsch" == first.language() and second.shortcuts()["draw"] == "q"
    assert settings_module.settings_unreadable()
    state["held"] = False
    second.set_skipped_version("1.4.0")
    assert not settings_module.settings_unreadable()
    fresh = SettingsManager()
    assert (fresh.language(), fresh.shortcuts()["draw"], fresh.skipped_version()) == ("Deutsch", "q", "1.4.0")


def test_a_change_inside_a_table_keeps_the_tables_other_entries_in_the_file(settings_file, monkeypatch):
    """Regression guard: after a start with the file held, the first move of the toolbar wrote its position
    alone over the saved tool, colour and size, and skipping a version turned the update checks back on."""
    first = SettingsManager()
    first.set_toolbar_state(tool="RECT", color="#00c853", size=8, position=[10, 20])
    first.set_update_check(False)
    assert flush_writes(5)
    settings_module._saved.clear()  # a new start
    state = hold(monkeypatch, settings_file)
    manager = SettingsManager()
    assert manager.toolbar_state() == {}
    state["held"] = False
    manager.set_toolbar_state(position=[100, 200])
    manager.set_skipped_version("1.4.0")
    fresh = SettingsManager()
    saved = fresh.toolbar_state()
    assert (saved["tool"], saved["color"], saved["size"], saved["position"]) == ("RECT", "#00c853", 8, [100, 200])
    assert fresh.update_check() is False and fresh.skipped_version() == "1.4.0"


def test_a_change_refused_while_the_file_was_held_is_saved_once_it_can_be(settings_file, monkeypatch):
    """Regression guard: the next manager made (the toolbar's, after the licence unlocks again) read the file
    and dropped the change."""
    first = SettingsManager()
    first.set_language("Deutsch")
    assert flush_writes(5)
    state = hold(monkeypatch, settings_file)
    held = SettingsManager()
    held.set_skipped_version("1.4.0")  # refused
    state["held"] = False
    later = SettingsManager()
    assert later.skipped_version() == "1.4.0" == held.skipped_version() and later.language() == "Deutsch"
    assert flush_writes(5)
    settings_module._saved.clear()
    assert SettingsManager().skipped_version() == "1.4.0"  # and it reached the file


def test_a_change_the_disk_refused_survives_the_next_manager_and_reaches_the_file(settings_file, monkeypatch):
    """Regression guard: the next manager made (the toolbar's, after the licence unlocks again) read the older
    file over the change, and the next change of anything else wrote it away for good."""
    first = SettingsManager()
    first.set_skipped_version("1.3.5")
    assert flush_writes(5)
    replace = persistence.os.replace

    def refuse(*args, **kwargs):
        raise PermissionError("held by another program")

    monkeypatch.setattr(persistence.os, "replace", refuse)
    first.set_language("Deutsch")
    later = SettingsManager()  # reads the file, which still says nothing of the language
    assert later.language() == "Deutsch" == first.language() and later.skipped_version() == "1.3.5"
    monkeypatch.setattr(persistence.os, "replace", replace)
    later.set_toolbar_state(size=7)
    assert flush_writes(5) and persistence.unsaved_files() == []
    settings_module._saved.clear()
    fresh = SettingsManager()
    assert (fresh.language(), fresh.skipped_version(), fresh.toolbar_state()["size"]) == ("Deutsch", "1.3.5", 7)


def test_a_change_held_back_is_written_once_the_file_can_be_read_with_no_further_change(settings_file, monkeypatch):
    """Regression guard: it stayed in memory until another change or another manager came; quitting first lost
    it without a word."""
    SettingsManager().set_skipped_version("1.3.5")
    assert flush_writes(5)
    settings_module._saved.clear()
    state = hold(monkeypatch, settings_file)
    manager = SettingsManager()
    manager.set_language("Deutsch")
    assert settings_module.save_held_settings() is False  # still held: as the watch and quitting find it
    state["held"] = False
    assert settings_module.save_held_settings() is True and flush_writes(5)
    assert settings_module.save_held_settings() is True  # nothing left: nothing written again
    saved = json.loads(settings_file.read_text(encoding="utf-8"))
    assert saved["language"] == "Deutsch" and saved["updates"]["skipped_version"] == "1.3.5"


def test_a_window_moved_after_a_held_start_keeps_the_other_windows_places(settings_file, monkeypatch):
    """Regression guard: the places are a table inside the toolbar's table, and it was replaced whole."""
    places = {"settings": [10, 20], "snapshots": [30, 40], "info": [50, 60]}
    SettingsManager().set_toolbar_state(tool="RECT", panels=places)
    assert flush_writes(5)
    settings_module._saved.clear()
    state = hold(monkeypatch, settings_file)
    manager = SettingsManager()
    state["held"] = False
    manager.set_toolbar_state(panels={"settings": [1, 2]})
    settings_module._saved.clear()
    saved = SettingsManager().toolbar_state()
    assert saved["panels"] == {**places, "settings": [1, 2]} and saved["tool"] == "RECT"


@pytest.mark.parametrize("garbage", ["{not json", "[1, 2]"])
def test_a_file_damaged_while_vitralis_runs_doesnt_reset_what_it_knows(settings_file, garbage):
    """Regression guard: the next manager made took the defaults from the damaged file, over this run's
    shortcuts and language."""
    first = SettingsManager()
    first.set_shortcuts({**DEFAULT_SHORTCUTS, "draw": "q"})
    assert flush_writes(5)
    settings_file.write_text(garbage, encoding="utf-8")
    later = SettingsManager()
    assert later.shortcuts()["draw"] == "q" == first.shortcuts()["draw"]
    assert flush_writes(5)
    assert settings_file.with_name(settings_file.name + DAMAGED_SUFFIX).read_text(encoding="utf-8") == garbage
    assert json.loads(settings_file.read_text(encoding="utf-8"))["shortcuts"]["draw"] == "q"  # mended


def test_a_write_the_disk_refused_is_never_replayed_over_a_file_that_cant_be_read(settings_file, monkeypatch):
    """Regression guard: making a manager retried the refused write first, over a file that had since been
    replaced and couldn't be read: what it held was gone."""
    first = SettingsManager()
    first.set_skipped_version("1.3.5")
    assert flush_writes(5)
    replace = persistence.os.replace

    def refuse(*args, **kwargs):
        raise PermissionError("held by another program")

    monkeypatch.setattr(persistence.os, "replace", refuse)
    first.set_language("Deutsch")
    assert flush_writes(5, retry=False) and persistence.unsaved_files() == [settings_file]
    monkeypatch.setattr(persistence.os, "replace", replace)
    settings_file.write_text(json.dumps({"toolbar": {"size": 9}}), encoding="utf-8")  # mended by hand meanwhile
    theirs = settings_file.read_bytes()
    state = hold(monkeypatch, settings_file)
    later = SettingsManager()
    assert flush_writes(5)
    state["held"] = False
    assert settings_file.read_bytes() == theirs  # not written over while it couldn't be read
    assert persistence.unsaved_files() == [] and later.language() == "Deutsch"
    assert settings_module.save_held_settings() and flush_writes(5)
    saved = json.loads(settings_file.read_text(encoding="utf-8"))
    assert saved["language"] == "Deutsch" and saved["toolbar"]["size"] == 9  # theirs kept, ours laid over


def test_a_file_saved_with_a_byte_order_mark_is_read(settings_file):
    """Regression guard: mended by hand in an editor that leaves the mark, it counted as damaged."""
    settings_file.write_bytes(b"\xef\xbb\xbf" + json.dumps({"language": "Deutsch"}).encode())
    assert SettingsManager().language() == "Deutsch"
    assert not settings_file.with_name(settings_file.name + DAMAGED_SUFFIX).exists()


@pytest.mark.parametrize("content", ['{"language": "Deutsch"}'.encode("utf-16"), b'{"language": "caf\xe9"}'])
def test_a_file_that_isnt_utf8_text_is_damaged_not_a_crash(settings_file, content):
    """Regression guard: the decoding error escaped, and Vitralis stopped while starting."""
    settings_file.write_bytes(content)
    manager = SettingsManager()
    assert manager.shortcuts() == DEFAULT_SHORTCUTS and not settings_module.settings_unreadable()
    assert settings_file.with_name(settings_file.name + DAMAGED_SUFFIX).read_bytes() == content
    manager.set_skipped_version("1.4.0")
    assert SettingsManager().skipped_version() == "1.4.0"


def test_a_file_windows_wont_even_say_exists_counts_as_unreadable(settings_file, monkeypatch, caplog):
    """Regression guard: asking whether the file exists raised, and Vitralis didn't start."""
    SettingsManager().set_language("Deutsch")
    assert flush_writes(5)
    settings_module._saved.clear()
    kind = type(settings_file)
    monkeypatch.setattr(kind, "exists", lambda self, **kwargs: (_ for _ in ()).throw(PermissionError("denied")))
    monkeypatch.setattr(kind, "read_bytes", lambda self: (_ for _ in ()).throw(PermissionError("denied")))
    with caplog.at_level(logging.ERROR, "vitralis.settings"):
        manager = SettingsManager()
    assert manager.shortcuts() == DEFAULT_SHORTCUTS and settings_module.settings_unreadable()  # the defaults
    assert any("couldn't read" in r.getMessage() for r in caplog.records)


def test_once_the_file_can_be_read_again_a_change_keeps_the_rest(settings_file, monkeypatch):
    first = SettingsManager()
    first.set_language("Deutsch")
    first.set_skipped_version("1.3.5")
    assert flush_writes(5)
    state = hold(monkeypatch, settings_file)
    manager = SettingsManager()
    manager.set_skipped_version("1.4.0")  # refused: the file is held
    state["held"] = False
    manager.set_update_check(False)
    fresh = SettingsManager()
    assert fresh.language() == "Deutsch"  # kept from the file
    assert fresh.skipped_version() == "1.4.0" and fresh.update_check() is False  # what changed since wins


def test_a_failed_save_is_logged(settings_file, monkeypatch, caplog):
    def refuse(*args, **kwargs):
        raise PermissionError("read-only")

    manager = SettingsManager()
    monkeypatch.setattr(type(settings_file), "write_text", refuse)
    with caplog.at_level(logging.ERROR, "vitralis.persistence"):
        manager.set_skipped_version("1.4.0")
        assert flush_writes(5)
    assert any("couldn't save" in r.getMessage() and "settings.json" in r.getMessage() for r in caplog.records)
    assert manager.skipped_version() == "1.4.0"  # still holds for this run


def test_without_a_language_it_starts_in_english(settings_file):
    assert SettingsManager(lambda: None).language() == "English"


@pytest.mark.parametrize("language", ["Galego", "Galego reintegrado", "日本語"])
def test_the_installers_language_is_the_first_one(settings_file, language):
    """Installed in Galician, Vitralis starts in Galician; nothing is written until one is picked."""
    assert SettingsManager(lambda: language).language() == language
    assert not settings_file.exists()


def test_a_language_picked_in_settings_beats_the_installers(settings_file):
    SettingsManager(lambda: "Galego").set_language("Deutsch")
    assert SettingsManager(lambda: "Galego").language() == "Deutsch"


def test_a_file_without_a_language_still_takes_the_installers(settings_file):
    settings_file.write_text(json.dumps({"shortcuts": {"draw": "q"}}), encoding="utf-8")
    assert SettingsManager(lambda: "Français").language() == "Français"


def test_an_unknown_installer_language_is_logged_and_english(settings_file, caplog):
    with caplog.at_level(logging.WARNING, "vitralis.settings"):
        assert SettingsManager(lambda: "Klingon").language() == "English"
    assert any("Klingon" in r.getMessage() for r in caplog.records)


def test_with_no_choice_and_no_installer_it_speaks_the_systems_language(settings_file, monkeypatch):
    monkeypatch.setattr(settings_module, "system_language", lambda: "Português")
    assert SettingsManager(lambda: None).language() == "Português"
    assert SettingsManager(lambda: "Klingon").language() == "Português"
    assert SettingsManager(lambda: "Galego").language() == "Galego"  # the one installed in comes first
    assert not settings_file.exists()  # shown, not chosen: a change of the system's is still followed
    SettingsManager().set_language("Deutsch")
    assert SettingsManager(lambda: None).language() == "Deutsch"


def test_the_default_source_is_the_registry(settings_file, monkeypatch):
    monkeypatch.setattr(settings_module, "installer_language", lambda: "Español")
    assert SettingsManager().language() == "Español"


# --- damaged values -----------------------------------------------------------------------------------------


@pytest.mark.parametrize("saved", [["d"], "d", 7, None])
def test_shortcuts_that_arent_a_table_fall_back_to_the_defaults(settings_file, saved, caplog):
    """Regression guard: a list here used to raise when the toolbar asked for its shortcuts."""
    settings_file.write_text(json.dumps({"shortcuts": saved}), encoding="utf-8")
    with caplog.at_level(logging.WARNING, "vitralis.settings"):
        assert SettingsManager().shortcuts() == DEFAULT_SHORTCUTS
    assert caplog.records


def test_unknown_actions_and_keys_that_arent_text_are_ignored(settings_file):
    saved = {"draw": "q", "pan": 5, "fly": "f", "undo": ""}
    settings_file.write_text(json.dumps({"shortcuts": saved}), encoding="utf-8")
    assert SettingsManager().shortcuts() == {**DEFAULT_SHORTCUTS, "draw": "q", "undo": ""}


@pytest.mark.parametrize("saved", ["Klingon", 7, ["Galego"]])
def test_a_saved_language_vitralis_doesnt_have_falls_back(settings_file, saved, caplog):
    settings_file.write_text(json.dumps({"language": saved}), encoding="utf-8")
    with caplog.at_level(logging.WARNING, "vitralis.settings"):
        assert SettingsManager(lambda: None).language() == "English"
        assert SettingsManager(lambda: "Galego").language() == "Galego"
    assert caplog.records


def test_a_save_leaves_no_temporary_file(settings_file):
    SettingsManager().set_language("Deutsch")
    assert flush_writes(5)
    assert [p.name for p in settings_file.parent.iterdir() if p.suffix == ".tmp"] == []


# --- the toolbar's state ------------------------------------------------------------------------------------


def test_no_toolbar_state_until_one_is_saved(settings_file):
    assert SettingsManager().toolbar_state() == {}


def test_the_toolbar_state_survives_a_restart_part_by_part(settings_file):
    manager = SettingsManager()
    manager.set_toolbar_state(tool="ARROW", color="#12AB34")
    manager.set_toolbar_state(size=9, position=[40, -60], hidden=True)
    assert SettingsManager().toolbar_state() == {
        "tool": "ARROW",
        "color": "#12ab34",
        "size": 9,
        "position": [40, -60],
        "hidden": True,
    }


def test_saving_the_same_toolbar_state_writes_nothing(settings_file, monkeypatch):
    manager = SettingsManager()
    manager.set_toolbar_state(tool="LINE")
    writes = []
    monkeypatch.setattr(settings_module, "write_in_background", lambda *a, **k: writes.append(a))
    manager.set_toolbar_state(tool="LINE")
    assert writes == []
    manager.set_toolbar_state(tool="PEN", hidden=True)
    assert len(writes) == 1
    manager.set_toolbar_state(hidden=True)
    assert len(writes) == 1


@pytest.mark.parametrize(
    "saved",
    [
        "PEN",
        {"tool": "LASER", "color": "red", "size": 0, "position": [1], "hidden": "yes"},
        {"tool": 3, "color": 255, "size": "5", "position": "1,2", "hidden": 1},
        {"size": True, "position": [1.5, 2]},
        {"size": 5000, "position": [True, False]},
    ],
)
def test_damaged_toolbar_state_is_left_out(settings_file, saved):
    settings_file.write_text(json.dumps({"toolbar": saved}), encoding="utf-8")
    assert SettingsManager().toolbar_state() == {}


def test_a_damaged_toolbar_entry_is_replaced_on_the_next_save(settings_file):
    settings_file.write_text(json.dumps({"toolbar": "PEN", "language": "Deutsch"}), encoding="utf-8")
    manager = SettingsManager()
    manager.set_toolbar_state(size=7)
    assert SettingsManager().toolbar_state() == {"size": 7} and SettingsManager().language() == "Deutsch"


def test_where_the_windows_were_left_survives_a_restart(settings_file):
    manager = SettingsManager()
    manager.set_toolbar_state(panels={"snapshots": [30, 200], "color": [-250, 0]})
    assert SettingsManager().toolbar_state() == {"panels": {"snapshots": [30, 200], "color": [-250, 0]}}


@pytest.mark.parametrize(
    ("saved", "kept"),
    [
        ("beside", None),
        (
            {"settings": [1, 2], "wizard": [3, 4], "info": [1.5, 2], "color": "0,0", "snapshots": [True, 1]},
            {"settings": [1, 2]},
        ),
        ({"settings": [1]}, {}),
    ],
)
def test_damaged_window_places_are_left_out(settings_file, saved, kept):
    settings_file.write_text(json.dumps({"toolbar": {"panels": saved}}), encoding="utf-8")
    assert SettingsManager().toolbar_state().get("panels") == kept


def test_a_shortcut_is_shown_in_capitals_and_none_as_a_dash():
    from vitralis.settings import display_key, key_hint

    assert display_key("ctrl+q") == "CTRL+Q" and display_key("") == "—"
    assert key_hint("Undo", "z") == "Undo  [Z]" and key_hint("Undo", "") == "Undo"


@pytest.mark.parametrize("tool", [["PEN"], {"name": "PEN"}, 7, None])
def test_a_saved_tool_that_isnt_text_is_left_out_not_a_crash(settings_file, tool):
    """Regression guard: a list or a table for the tool raised, and the toolbar couldn't be built."""
    settings_file.write_text(json.dumps({"toolbar": {"tool": tool, "size": 8}}), encoding="utf-8")
    assert SettingsManager().toolbar_state() == {"size": 8}


@pytest.mark.property
# Each example makes a folder and writes a file: on a busy disk one took 304 ms against Hypothesis' 200 ms
# deadline and failed the suite, then 3 ms on the replay. The test is about values, not speed.
@settings(deadline=None)
@given(
    st.dictionaries(
        st.sampled_from(["toolbar", "updates", "shortcuts", "language", "tool", "color", "size", "panels", "check"]),
        st.recursive(
            st.none() | st.booleans() | st.integers() | st.text(max_size=6),
            lambda inner: (
                st.lists(inner, max_size=3)
                | st.dictionaries(
                    st.sampled_from(["tool", "color", "size", "position", "hidden", "panels", "skipped", "draw"]),
                    inner,
                    max_size=4,
                )
            ),
            max_leaves=8,
        ),
    )
)
def test_whatever_the_file_holds_every_setting_reads_without_raising(tmp_path_factory, content):
    """A file mended by hand may hold anything JSON can: each getter then gives a value of its kind."""
    path = tmp_path_factory.mktemp("settings") / "settings.json"
    path.write_text(json.dumps(content), encoding="utf-8")
    saved_file = settings_module.SETTINGS_FILE
    settings_module.SETTINGS_FILE = path
    try:
        manager = SettingsManager(lambda: None)
        assert set(manager.shortcuts()) == set(DEFAULT_SHORTCUTS)
        assert isinstance(manager.language(), str) and isinstance(manager.skipped_version(), str)
        assert isinstance(manager.update_check(), bool) and isinstance(manager.toolbar_state(), dict)
    finally:
        assert flush_writes(5)
        settings_module.SETTINGS_FILE = saved_file


def test_settings_nested_beyond_reading_are_damaged_not_a_crash(settings_file):
    settings_file.write_text("[" * 100_000 + "]" * 100_000, encoding="utf-8")
    assert SettingsManager().shortcuts() == DEFAULT_SHORTCUTS
    assert settings_file.with_name(settings_file.name + DAMAGED_SUFFIX).exists()


def test_a_saved_place_off_any_screen_is_left_out(settings_file):
    """Regression guard: a number too big for a position reached Qt, which raised: Vitralis stopped at every
    start, with a file that is valid JSON and so was never kept aside."""
    saved = {"position": [3_000_000_000, 0], "panels": {"settings": [0, -(10**12)], "info": [5, 6]}, "size": 8}
    settings_file.write_text(json.dumps({"toolbar": saved}), encoding="utf-8")
    assert SettingsManager().toolbar_state() == {"size": 8, "panels": {"info": [5, 6]}}


def test_update_settings_saved_by_vitralis_1_3_are_read_and_renamed_when_changed(settings_file):
    """1.3 saved ``check`` and ``skipped``; the family's names are ``check_automatically`` and
    ``skipped_version``. The old ones count until the setting is next changed, then only the new name stays."""
    settings_file.write_text(json.dumps({"updates": {"check": False, "skipped": "1.4.0"}}), encoding="utf-8")
    manager = SettingsManager()
    assert manager.update_check() is False and manager.skipped_version() == "1.4.0"
    manager.set_skipped_version("1.5.0")
    manager.set_update_check(True)
    assert flush_writes(5)
    saved = json.loads(settings_file.read_text(encoding="utf-8"))["updates"]
    assert saved == {"skipped_version": "1.5.0", "check_automatically": True}


def test_the_last_check_is_saved_and_a_damaged_one_reads_as_none(settings_file):
    manager = SettingsManager()
    assert manager.last_check() is None
    manager.set_last_check(1_800_000_000.5)
    assert SettingsManager().last_check() == 1_800_000_000.5
    for damaged in ("yesterday", True, -1, 1e300, None, [1]):
        settings_file.write_text(json.dumps({"updates": {"last_check": damaged}}), encoding="utf-8")
        assert SettingsManager().last_check() is None, damaged


@pytest.mark.parametrize("skipped", ["latest", "1.4", "x" * 70, ""])
def test_a_skipped_version_that_isnt_one_reads_as_none(settings_file, skipped):
    settings_file.write_text(json.dumps({"updates": {"skipped_version": skipped}}), encoding="utf-8")
    assert SettingsManager().skipped_version() == ""


@pytest.mark.parametrize("check", ["no", 0, None])
def test_a_check_switch_that_isnt_true_or_false_reads_as_on(settings_file, check):
    settings_file.write_text(json.dumps({"updates": {"check_automatically": check}}), encoding="utf-8")
    assert SettingsManager().update_check() is True
