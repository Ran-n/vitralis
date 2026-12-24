#!/usr/bin/env python3
"""
Authors: Ran# <ran.hash@proton.me>
Created: 2026/12/24 22:36:42.604527
Revised: 2026/12/24 23:16:22.477564

What only Windows itself can do to run an update's setup as an administrator without anybody changing it first:
open a file so that no other program can write, move or delete it, and start a program with administrator rights.
What is run, and when it is safe to let go of the file, is ``setup``'s. Vitralis's own exe is never run this way:
PyInstaller unpacks it into a folder the user's other programs can write to.
"""

import ctypes
import msvcrt
import os
import subprocess
from collections.abc import Iterator
from contextlib import contextmanager
from ctypes import wintypes
from dataclasses import dataclass
from pathlib import Path
from typing import BinaryIO

GENERIC_READ = 0x8000_0000
FILE_SHARE_READ = 0x1
OPEN_EXISTING = 3
INVALID_HANDLE = ctypes.c_void_p(-1).value
LONG_PATH, LONG_UNC_PATH = "\\\\?\\", "\\\\?\\UNC\\"
LONGEST_PATH = 32_768
ERROR_CANCELLED, ERROR_BLOCKED_BY_POLICY = 1223, 1260
"""What Windows says when the user refuses its administrator prompt, and when a policy refuses for them."""
SEE_MASK_NOCLOSEPROCESS, SEE_MASK_NOASYNC, SEE_MASK_FLAG_NO_UI = 0x40, 0x100, 0x400
"""The last: Windows shows its administrator prompt, but no error box of its own; Vitralis says what went wrong."""
WAIT_OBJECT_0, WAIT_TIMEOUT = 0, 0x102


class Declined(Exception):
    """Administrator permission wasn't given: the user said no to Windows's prompt, or a policy allows none."""


@dataclass(frozen=True, slots=True)
class LockedFile:
    file: BinaryIO
    path: Path
    """Where the file really is, with no link on the way: a link could be turned elsewhere while it is locked."""


@contextmanager
def locked(path: Path) -> Iterator[LockedFile]:
    """``path`` open for reading, and for as long as this lasts, no other program can write, move or delete it."""
    kernel32 = ctypes.WinDLL("kernel32", use_last_error=True)
    kernel32.CreateFileW.argtypes = [
        wintypes.LPCWSTR,
        wintypes.DWORD,
        wintypes.DWORD,
        ctypes.c_void_p,
        wintypes.DWORD,
        wintypes.DWORD,
        wintypes.HANDLE,
    ]
    kernel32.CreateFileW.restype = wintypes.HANDLE
    handle = kernel32.CreateFileW(str(path), GENERIC_READ, FILE_SHARE_READ, None, OPEN_EXISTING, 0, None)
    if handle == INVALID_HANDLE:
        raise ctypes.WinError(ctypes.get_last_error())
    with os.fdopen(msvcrt.open_osfhandle(handle, os.O_RDONLY | os.O_BINARY), "rb") as file:
        yield LockedFile(file, _real_path(kernel32, handle))


def _real_path(kernel32: ctypes.WinDLL, handle: int) -> Path:
    kernel32.GetFinalPathNameByHandleW.argtypes = [wintypes.HANDLE, wintypes.LPWSTR, wintypes.DWORD, wintypes.DWORD]
    text = ctypes.create_unicode_buffer(LONGEST_PATH)
    length = kernel32.GetFinalPathNameByHandleW(handle, text, LONGEST_PATH, 0)
    if not 0 < length < LONGEST_PATH:
        raise ctypes.WinError(ctypes.get_last_error())
    if text.value.startswith(LONG_UNC_PATH):
        return Path("\\\\" + text.value.removeprefix(LONG_UNC_PATH))
    return Path(text.value.removeprefix(LONG_PATH))


class _ShellExecuteInfo(ctypes.Structure):
    _fields_ = (
        ("cbSize", wintypes.DWORD),
        ("fMask", wintypes.ULONG),
        ("hwnd", wintypes.HWND),
        ("lpVerb", wintypes.LPCWSTR),
        ("lpFile", wintypes.LPCWSTR),
        ("lpParameters", wintypes.LPCWSTR),
        ("lpDirectory", wintypes.LPCWSTR),
        ("nShow", ctypes.c_int),
        ("hInstApp", wintypes.HINSTANCE),
        ("lpIDList", ctypes.c_void_p),
        ("lpClass", wintypes.LPCWSTR),
        ("hkeyClass", wintypes.HKEY),
        ("dwHotKey", wintypes.DWORD),
        ("hIcon", wintypes.HANDLE),
        ("hProcess", wintypes.HANDLE),
    )


class ElevatedProcess:
    """A program started with administrator rights."""

    def __init__(self, handle: int) -> None:
        self._handle = handle
        self._kernel32 = ctypes.WinDLL("kernel32", use_last_error=True)
        self._kernel32.WaitForSingleObject.argtypes = [wintypes.HANDLE, wintypes.DWORD]
        self._kernel32.GetExitCodeProcess.argtypes = [wintypes.HANDLE, ctypes.POINTER(wintypes.DWORD)]
        self._kernel32.CloseHandle.argtypes = [wintypes.HANDLE]

    def wait(self, seconds: float) -> int | None:
        """Its exit code, or ``None`` when it still runs after ``seconds``."""
        waited = self._kernel32.WaitForSingleObject(self._handle, int(seconds * 1000))
        if waited == WAIT_TIMEOUT:
            return None
        code = wintypes.DWORD()
        if waited != WAIT_OBJECT_0 or not self._kernel32.GetExitCodeProcess(self._handle, ctypes.byref(code)):
            raise ctypes.WinError(ctypes.get_last_error())
        return code.value

    def close(self) -> None:
        """Stop watching it; it runs on."""
        self._kernel32.CloseHandle(self._handle)


def start_elevated(program: Path, arguments: list[str], folder: Path) -> ElevatedProcess:
    """Start ``program`` in ``folder`` as an administrator, once the user has agreed. ``Declined`` when the user
    says no; ``OSError`` when it can't be started."""
    shell32 = ctypes.WinDLL("shell32", use_last_error=True)
    shell32.ShellExecuteExW.argtypes = [ctypes.POINTER(_ShellExecuteInfo)]
    info = _ShellExecuteInfo(
        cbSize=ctypes.sizeof(_ShellExecuteInfo),
        fMask=SEE_MASK_NOCLOSEPROCESS | SEE_MASK_NOASYNC | SEE_MASK_FLAG_NO_UI,
        lpVerb="runas",
        lpFile=str(program),
        lpParameters=subprocess.list2cmdline(arguments),
        lpDirectory=str(folder),
    )
    if not shell32.ShellExecuteExW(ctypes.byref(info)):
        raise _start_error(ctypes.get_last_error())
    if not info.hProcess:
        raise OSError("it started without a process to wait for")
    return ElevatedProcess(info.hProcess)


def _start_error(code: int) -> Exception:
    return Declined() if code in (ERROR_CANCELLED, ERROR_BLOCKED_BY_POLICY) else ctypes.WinError(code)


def user_name() -> str:
    """This process's Windows account name."""
    advapi32 = ctypes.WinDLL("advapi32", use_last_error=True)
    size = wintypes.DWORD(257)
    name = ctypes.create_unicode_buffer(size.value)
    if not advapi32.GetUserNameW(name, ctypes.byref(size)):
        raise ctypes.WinError(ctypes.get_last_error())
    return name.value
