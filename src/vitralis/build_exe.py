#!/usr/bin/env python3
"""
Authors: Ran# <ran.hash@proton.me>
Created: 2026/11/23 00:22:20.654369
Revised: 2026/12/22 10:33:54.113766

The PyInstaller half of ``uv run build``: write the spec for the windowed one-file exe, strip from it every file
that would put the build machine's folder inside the exe, then build the exe from it.
"""

import subprocess
import sys
from pathlib import Path

from vitralis.icons import BUNDLED_FOLDERS

INSTALL_RECORD = "direct_url.json"
"""Written into a distribution's ``.dist-info`` when it was installed from a path or URL (Vitralis itself, installed
editable by ``uv sync``): it holds the build machine's folder, the user's name included, so no exe may carry it."""
SPEC_ANALYSED = "pyz = PYZ(a.pure)"
"""The line of a generated spec right after the analysis, where its collected files can still be filtered."""
SPEC_FILTER = f"a.datas = [entry for entry in a.datas if os.path.basename(entry[0]) != {INSTALL_RECORD!r}]\n"


def bundled_data(package: Path) -> list[str]:
    """PyInstaller's ``--add-data`` for every picture folder the app reads, at the same place in the exe."""
    sep = ";" if sys.platform == "win32" else ":"
    return [f"--add-data={package / folder}{sep}{folder.as_posix()}" for folder in BUNDLED_FOLDERS]


def without_install_records(spec: str) -> str:
    """``spec`` with a filter that drops every ``direct_url.json`` from the files the exe bundles: PyInstaller
    copies the ``.dist-info`` of each package whose code reads its own metadata (``version("vitralis")``)."""
    if SPEC_ANALYSED not in spec:
        raise ValueError(f"the generated spec has no {SPEC_ANALYSED!r} line to filter before")
    return spec.replace(SPEC_ANALYSED, "import os\n" + SPEC_FILTER + SPEC_ANALYSED, 1)


def spec_command(exe_name: str, script: Path, paths: dict[str, Path]) -> list[str]:
    """``pyi-makespec`` for the windowed one-file exe; ``paths`` holds ``build``, ``src``, ``ico`` and ``package``."""
    return [
        sys.executable,
        "-m",
        "PyInstaller.utils.cliutils.makespec",
        "--onefile",
        "--windowed",
        f"--icon={paths['ico']}",
        f"--name={exe_name}",
        f"--specpath={paths['build']}",
        f"--paths={paths['src']}",
        *bundled_data(paths["package"]),
        str(script),
    ]


def build_command(spec: Path, build: Path, dist: Path) -> list[str]:
    """PyInstaller run on ``spec``, working in ``build`` and writing the exe into ``dist``."""
    return [sys.executable, "-m", "PyInstaller", "--noconfirm", f"--distpath={dist}", f"--workpath={build}", str(spec)]


def run_step(command: list[str], failure: str) -> None:
    """Run ``command``; when it fails, say ``failure`` and exit with its code."""
    result = subprocess.run(command)
    if result.returncode != 0:
        print(f"\n{failure}")
        sys.exit(result.returncode)


def build_exe(exe_name: str, script: Path, paths: dict[str, Path], dist: Path) -> Path:
    """Write the spec, strip the install records from it, build the exe into ``dist`` and return its path."""
    print("Writing the PyInstaller spec...")
    run_step(spec_command(exe_name, script, paths), "Writing the spec failed.")
    spec = paths["build"] / f"{exe_name}.spec"
    spec.write_text(without_install_records(spec.read_text(encoding="utf-8")), encoding="utf-8")
    print("Running PyInstaller...")
    run_step(build_command(spec, paths["build"], dist), "Build failed.")
    return dist / f"{exe_name}.exe"
