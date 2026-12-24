#!/usr/bin/env python3
"""
Authors: Ran# <ran.hash@proton.me>
Created: 2026/12/24 22:36:42.674403
Revised: 2026/12/24 23:16:22.891307

Updating a copy installed for all users through its setup, with the administrator's run stood in for by a fake (the
installer's own half needs a real one: ``packaging/windows/test-installer.ps1``). The lock on the setup file is the
real one: while the setup reads itself, nothing can write, move or delete it.
"""

import os
import shutil
import subprocess
import sys

import pytest

if sys.platform != "win32":
    pytest.skip("administrators' prompts and file locks are Windows's", allow_module_level=True)

import _winapi

from tests.updates.fakes import PUBLIC, SECRET, TARGET, minisig, release
from vitralis.updates import elevation
from vitralis.updates.download import Download, Proof
from vitralis.updates.elevation import Declined, ElevatedProcess, locked, user_name
from vitralis.updates.rules import ADMINISTRATOR_FAILED, NO_PERMISSION, Offer, SwapFailed
from vitralis.updates.setup import NOTE_NAME, Note, delete_setup, leave_note, run_setup, take_note
from vitralis.updates.signature.hashes import hash_bytes
from vitralis.updates.signature.minisign import accept, trusted_comment
from vitralis.updates.target import installer_name

SETUP = b"MZ setup" * 1000


@pytest.fixture
def exe(tmp_path):
    path = tmp_path / "Program Files" / "Vitralis" / "vitralis.exe"
    path.parent.mkdir(parents=True)
    path.write_bytes(b"old")
    return path


@pytest.fixture
def new(tmp_path):
    path = tmp_path / "updates" / "vitralis-update-abc.exe"
    path.parent.mkdir()
    path.write_bytes(SETUP)
    asset, hashed = installer_name("1.4.0", TARGET), hash_bytes(SETUP).blake3
    text = minisig(SETUP, SECRET, "1.4.0", asset)
    key, signature = accept((PUBLIC,), text, trusted_comment("1.4.0", asset, hashed))
    return Download(path, Offer(release("1.4.0"), asset, "", "", ""), Proof(hashed, key, signature))


class FakeSetup:
    """The administrator's run: ``during`` is what happens while it starts, ``code`` how it ends when it never gets
    to say it is ready."""

    def __init__(self, during=lambda program: None, code=None):
        self.during, self.code = during, code
        self.arguments, self.folder, self.closed = [], None, False

    def __call__(self, program, arguments, folder):
        self.arguments, self.folder = arguments, folder
        self.during(program)
        if self.code is None:
            (folder / f"vitralis-update-{self.switch('UPDATE')}.ready").touch()
        return self

    def switch(self, name):
        return next(a.split("=", 1)[1] for a in self.arguments if a.startswith(f"/{name}="))

    def wait(self, seconds):
        return self.code

    def close(self):
        self.closed = True


def test_the_setup_runs_silently_for_all_users_over_the_installed_folder(exe, new):
    setup = FakeSetup()
    run_setup(exe, new, "1.3.0", 1, setup)
    assert setup.arguments[:4] == ["/VERYSILENT", "/SUPPRESSMSGBOXES", "/NORESTART", "/ALLUSERS"]
    assert setup.switch("DIR") == str(exe.parent) and setup.folder == exe.parent and setup.closed
    # an administrator writes the log: only where no program of the user can turn it into another file
    assert setup.switch("LOG") == str(exe.parent / "vitralis-update.log")
    assert 0 < int(setup.switch("UPDATE")) < 2**31 and setup.switch("REOPENFOR") == user_name()
    assert take_note(new.path.parent) == Note(
        "1.3.0", "1.4.0", "https://github.com/Ran-n/vitralis/releases/tag/v1.4.0", str(new.path)
    )
    assert exe.read_bytes() == b"old"  # replacing it is the setup's


def test_nothing_can_change_the_setup_while_it_may_still_read_itself(exe, new, tmp_path):
    refused = []

    def attack(program):
        assert program.samefile(new.path) and program.read_bytes() == SETUP
        other = tmp_path / "other.exe"
        other.write_bytes(b"evil")
        for attempt in (
            lambda: new.path.write_bytes(b"evil"),
            new.path.unlink,
            lambda: new.path.rename(new.path.with_suffix(".moved")),
            lambda: os.replace(other, new.path),
            lambda: new.path.parent.rename(tmp_path / "moved"),
        ):
            with pytest.raises(PermissionError):
                attempt()
            refused.append(attempt)

    run_setup(exe, new, "1.3.0", 1, FakeSetup(attack))
    assert len(refused) == 5
    new.path.unlink()  # let go once the setup is ready


def test_a_link_turned_elsewhere_between_the_check_and_the_start_changes_nothing(exe, new, tmp_path):
    """The lock holds the file, not a link on the way to it: what runs must be the file that was checked."""
    link, elsewhere = tmp_path / "link", tmp_path / "elsewhere"
    elsewhere.mkdir()
    (elsewhere / new.path.name).write_bytes(b"evil")
    _winapi.CreateJunction(str(new.path.parent), str(link))
    through_link = Download(link / new.path.name, new.offer, new.proof)
    ran = []

    def turn_then_run(program):
        link.rmdir()
        _winapi.CreateJunction(str(elsewhere), str(link))
        assert through_link.path.read_bytes() == b"evil"
        assert not str(program).startswith("\\\\?\\")  # ShellExecuteExW doesn't take that form
        ran.append(program.read_bytes())

    run_setup(exe, through_link, "1.3.0", 1, FakeSetup(turn_then_run))
    assert ran == [SETUP]
    link.rmdir()


def test_a_setup_changed_after_the_download_never_runs(exe, new):
    new.path.write_bytes(SETUP + b"!")
    with pytest.raises(SwapFailed, match=ADMINISTRATOR_FAILED):
        run_setup(exe, new, "1.3.0", 1, FakeSetup(lambda program: pytest.fail("it ran")))
    assert not new.path.exists() and take_note(new.path.parent) is None


def test_a_no_to_the_prompt_changes_nothing_and_leaves_nothing(exe, new):
    def decline(program):
        raise Declined

    with pytest.raises(SwapFailed, match=NO_PERMISSION):
        run_setup(exe, new, "1.3.0", 1, FakeSetup(decline))
    assert list(new.path.parent.iterdir()) == [] and list(exe.parent.iterdir()) == [exe]


def test_a_setup_that_ends_before_it_is_ready_is_a_failure(exe, new, caplog):
    setup = FakeSetup(code=1)
    with pytest.raises(SwapFailed, match=ADMINISTRATOR_FAILED):
        run_setup(exe, new, "1.3.0", 1, setup)
    assert setup.closed and "ended with code 1" in caplog.text and list(new.path.parent.iterdir()) == []


def test_a_note_is_taken_once_and_an_unreadable_one_is_ignored(tmp_path, caplog):
    assert take_note(tmp_path) is None and caplog.text == ""
    note = Note("1.3.0", "1.4.0", "https://example.com", "x.exe")
    leave_note(tmp_path, note)
    assert take_note(tmp_path) == note and take_note(tmp_path) is None
    for text in ("{", "[]", "{}"):
        (tmp_path / NOTE_NAME).write_text(text, encoding="utf-8")
        assert take_note(tmp_path) is None and "can't be read" in caplog.text
    leave_note(tmp_path / "missing", note)
    assert "couldn't leave the note" in caplog.text


def test_only_the_updaters_own_setup_is_deleted_and_only_once_it_ended(tmp_path, caplog):
    folder = tmp_path / "updates"
    folder.mkdir()
    mine, other, outside = folder / "vitralis-update-1.exe", folder / "keep.txt", tmp_path / "vitralis-update-2.exe"
    for path in (mine, other, outside):
        path.write_bytes(b"x")
        with locked(path):
            delete_setup(Note("", "", "", str(path)), folder, seconds=0.01)
        assert path.exists()
        delete_setup(Note("", "", "", str(path)), folder)
    assert not mine.exists() and other.exists() and outside.exists()
    assert "couldn't delete" in caplog.text and "left alone" in caplog.text


def test_a_missing_file_cant_be_locked(tmp_path):
    with pytest.raises(FileNotFoundError), locked(tmp_path / "missing.exe"):
        pass


@pytest.mark.parametrize("code", [1223, 1260])
def test_a_refusal_by_the_user_or_by_a_policy_is_no_permission(code):
    assert isinstance(elevation._start_error(code), Declined)


def test_any_other_trouble_starting_the_setup_keeps_windows_own_reason():
    error = elevation._start_error(2)
    assert isinstance(error, FileNotFoundError) and error.winerror == 2


def test_a_process_is_watched_until_it_ends():
    child = subprocess.Popen([shutil.which("cmd"), "/c", "set /p x= & exit 7"], stdin=subprocess.PIPE)
    own = _winapi.GetCurrentProcess()
    watched = ElevatedProcess(_winapi.DuplicateHandle(own, int(child._handle), own, 0, False, 2))
    assert watched.wait(0.05) is None
    child.communicate(b"\n")
    assert watched.wait(10) == 7
    watched.close()
