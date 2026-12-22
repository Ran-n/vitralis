#!/usr/bin/env python3
"""
Authors: Ran# <ran.hash@proton.me>
Created: 2026/11/23 00:22:20.792191
Revised: 2026/12/22 10:33:54.491743

The PyInstaller half of ``uv run build``: the spec it writes drops every ``direct_url.json`` (it holds the build
machine's folder, the user's name included; v1.3.0's exe shipped one), the commands it runs, and a failed step
stopping the build.
"""

import subprocess
import sys
from pathlib import Path

import pytest

from vitralis import build_exe

ROOT = Path(__file__).resolve().parent.parent
PACKAGE = ROOT / "src" / "vitralis"


def paths_in(folder: Path) -> dict[str, Path]:
    return {"build": folder, "src": ROOT / "src", "ico": folder / "v.ico", "package": PACKAGE}


def collected(spec: str, datas: list[tuple[str, str, str]]) -> list[tuple[str, str, str]]:
    """What ``a.datas`` holds after the filter lines of ``spec`` ran on ``datas``."""
    filter_lines = spec[spec.index("import os\n") : spec.index(build_exe.SPEC_ANALYSED)]
    namespace = {"a": type("Analysis", (), {"datas": list(datas)})()}
    exec(filter_lines, namespace)
    return namespace["a"].datas


def test_a_real_generated_spec_drops_every_install_record_and_keeps_the_rest(tmp_path):
    result = subprocess.run(build_exe.spec_command("v", PACKAGE / "__main__.py", paths_in(tmp_path)), check=False)
    assert result.returncode == 0
    spec = build_exe.without_install_records((tmp_path / "v.spec").read_text(encoding="utf-8"))
    compile(spec, "v.spec", "exec")
    record = ("vitralis-1.3.0.dist-info\\direct_url.json", "D:\\somewhere\\direct_url.json", "DATA")
    other_record = ("httpx-0.28.dist-info/direct_url.json", "/x/direct_url.json", "DATA")
    kept = [
        ("vitralis-1.3.0.dist-info\\METADATA", "D:\\somewhere\\METADATA", "DATA"),
        ("media/logo/icon.png", "x", "DATA"),
    ]
    assert collected(spec, [record, *kept, other_record]) == kept


def test_a_spec_without_the_analysis_line_stops_the_build():
    with pytest.raises(ValueError, match="no 'pyz = PYZ"):
        build_exe.without_install_records("a = Analysis([])\n")


def test_the_spec_command_writes_a_windowed_one_file_exe_with_the_pictures(tmp_path):
    command = build_exe.spec_command("v", Path("main.py"), paths_in(tmp_path))
    assert command[:3] == [sys.executable, "-m", "PyInstaller.utils.cliutils.makespec"]
    assert {"--onefile", "--windowed", "--name=v", f"--specpath={tmp_path}", f"--icon={tmp_path / 'v.ico'}"} <= set(
        command
    )
    assert set(build_exe.bundled_data(PACKAGE)) <= set(command) and command[-1] == "main.py"


def test_the_exe_is_built_from_the_filtered_spec(monkeypatch, tmp_path):
    ran: list[list[str]] = []

    def run(command, failure):
        ran.append(command)
        if len(ran) == 1:
            (tmp_path / "v.spec").write_text("a = Analysis([])\npyz = PYZ(a.pure)\n", encoding="utf-8")

    monkeypatch.setattr(build_exe, "run_step", run)
    built = build_exe.build_exe("v", Path("main.py"), paths_in(tmp_path), tmp_path / "dist")
    assert built == tmp_path / "dist" / "v.exe"
    assert build_exe.SPEC_FILTER in (tmp_path / "v.spec").read_text(encoding="utf-8")
    assert ran[1] == build_exe.build_command(tmp_path / "v.spec", tmp_path, tmp_path / "dist")
    assert ran[1][-1] == str(tmp_path / "v.spec") and "--noconfirm" in ran[1]


def test_a_failed_step_says_why_and_exits_with_its_code(monkeypatch, capsys):
    monkeypatch.setattr(build_exe.subprocess, "run", lambda command: subprocess.CompletedProcess(command, 4))
    with pytest.raises(SystemExit) as raised:
        build_exe.run_step(["x"], "Build failed.")
    assert raised.value.code == 4 and "Build failed." in capsys.readouterr().out


def test_a_step_that_succeeds_goes_on(monkeypatch):
    monkeypatch.setattr(build_exe.subprocess, "run", lambda command: subprocess.CompletedProcess(command, 0))
    build_exe.run_step(["x"], "Build failed.")
