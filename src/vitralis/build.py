#!/usr/bin/env python3
"""
Authors: Ran# <ran.hash@proton.me>
Created: 2026/04/28 16:06:25.762869
Revised: 2026/12/22 10:33:54.068036
"""

import argparse
import os
import struct
import sys
import tomllib
from pathlib import Path

from vitralis.build_exe import build_exe, run_step
from vitralis.icons import APP_LOGO, LOGO_FOLDER
from vitralis.updates.target import RELEASE_TARGET_VARIABLE, TARGETS, asset_name


def png_to_ico(png_path: str, ico_path: str) -> None:
    """Convert a PNG to a multi-resolution ICO file."""
    from PyQt6.QtCore import QBuffer, QIODevice
    from PyQt6.QtGui import QPixmap
    from PyQt6.QtWidgets import QApplication

    app = QApplication.instance() or QApplication(sys.argv)  # noqa: F841

    src = QPixmap(png_path)
    if src.isNull():
        raise FileNotFoundError(f"Could not load icon: {png_path}")

    sizes = [16, 32, 48, 64, 128, 256]
    frames: list[bytes] = []
    for size in sizes:
        scaled = src.scaled(size, size)
        buf = QBuffer()
        buf.open(QIODevice.OpenModeFlag.WriteOnly)
        scaled.save(buf, "PNG")
        frames.append(bytes(buf.data()))

    n = len(frames)
    header = struct.pack("<HHH", 0, 1, n)
    data_offset = 6 + n * 16
    pos = data_offset
    offsets: list[int] = []
    for raw in frames:
        offsets.append(pos)
        pos += len(raw)

    directory = b""
    for i, raw in enumerate(frames):
        s = sizes[i]
        w = h = s if s < 256 else 0
        directory += struct.pack("<BBBBHHII", w, h, 0, 0, 1, 32, len(raw), offsets[i])

    with open(ico_path, "wb") as f:
        f.write(header + directory + b"".join(frames))
    print(f"Icon -> {ico_path}")


INSTALLER_SCRIPT = Path("packaging") / "windows" / "build-installer.ps1"
TARGET = "windows-x86_64"
"""What this machine builds: Vitralis runs on Windows on x86-64 only."""


def release_target(env: dict[str, str] | None = None) -> str | None:
    """``VITRALIS_RELEASE_TARGET`` when it names a target; ``None`` (a build from source) when unset. A value
    that isn't a target stops the build rather than ship an exe that would never update."""
    env = os.environ if env is None else env
    given = env.get(RELEASE_TARGET_VARIABLE, "")
    if not given:
        return None
    if given not in TARGETS:
        print(f"{RELEASE_TARGET_VARIABLE}={given!r} isn't a target; targets: {', '.join(TARGETS)}")
        sys.exit(2)
    return given


def write_build_info(package: Path, version: str, target: str | None) -> None:
    """``_version.py`` (the version the exe reports) and ``_release.py`` (its release target, ``None`` for a
    build from source), both read by the packaged exe."""
    (package / "_version.py").write_text(f'__version__ = "{version}"\n', encoding="utf-8")
    (package / "_release.py").write_text(f"TARGET = {target!r}\n", encoding="utf-8")


def installer_command(root: Path, exe: Path, ico: Path, dist: Path) -> list[str]:
    script = root / INSTALLER_SCRIPT
    return [
        "powershell",
        "-NoProfile",
        "-ExecutionPolicy",
        "Bypass",
        "-File",
        str(script),
        "-Binary",
        str(exe),
        "-OutputDirectory",
        str(dist),
        "-Icon",
        str(ico),
    ]


def build_installer(root: Path, exe: Path, ico: Path, dist: Path) -> None:
    """Run ``packaging/windows/build-installer.ps1`` around ``exe``; exits with its code when it fails (it says
    why, Inno Setup missing included)."""
    print("Building the installer...")
    run_step(installer_command(root, exe, ico, dist), "Installer build failed.")


def parse_arguments(argv: list[str]) -> argparse.Namespace:
    parser = argparse.ArgumentParser(prog="build", description="Build the Windows exe and its installer.")
    parser.add_argument("--no-installer", action="store_true", help="build only the exe (no Inno Setup needed)")
    return parser.parse_args(argv)


def main() -> None:
    args = parse_arguments(sys.argv[1:])
    # project root = src/vitralis/../../..
    here = os.path.dirname(os.path.abspath(__file__))
    root = os.path.dirname(os.path.dirname(here))

    with open(os.path.join(root, "pyproject.toml"), "rb") as f:
        version = tomllib.load(f)["project"]["version"]

    target = release_target()
    write_build_info(Path(here), version, target)
    print(f"Building Vitralis {version}, " + (f"release target {target}" if target else "a build from source"))

    exe_name = asset_name(version, TARGET).removesuffix(".exe")
    build, dist = Path(root) / "build", Path(root) / "dist"
    paths = {"build": build, "src": Path(root) / "src", "ico": build / "vitralis.ico", "package": Path(here)}
    build.mkdir(exist_ok=True)
    dist.mkdir(exist_ok=True)
    png_to_ico(str(Path(here) / LOGO_FOLDER / APP_LOGO), str(paths["ico"]))

    built = build_exe(exe_name, Path(here) / "__main__.py", paths, dist)
    print(f"\nDone ->      {built}")
    if not args.no_installer:
        build_installer(Path(root), built, paths["ico"], dist)


if __name__ == "__main__":
    main()
