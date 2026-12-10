# SPDX-FileCopyrightText: 2026 WildINTEL Project <https://wildintel.eu/>
# SPDX-License-Identifier: GPL-3.0-or-later
# Project: https://github.com/wildintelproject/wildintel-zooniverse
"""The desktop the app runs on: the OS's native "choose a folder" dialog for the web UI's "Browse…" button, and
opening a folder in its file manager.

This is a local desktop app whose backend and frontend always run on the
same machine — the browser tab it shows itself in is just how the UI is
drawn (see web.app_entry) — so the backend can pop a native dialog on that
machine's own display. Rather than bundling a GUI toolkit (the PyInstaller
spec deliberately excludes tkinter, which is also awkward to bundle
cross-platform), this shells out to whatever dialog tool the platform
already ships with."""
from __future__ import annotations

import os
import platform
import shutil
import subprocess
from pathlib import Path


class FolderPickerUnavailable(RuntimeError):
    """No native folder dialog could be found or run on this machine."""


def _pick_linux(title: str) -> str | None:
    if shutil.which("zenity"):
        cmd = ["zenity", "--file-selection", "--directory", f"--title={title}"]
    elif shutil.which("kdialog"):
        cmd = ["kdialog", "--getexistingdirectory", ".", f"--title={title}"]
    else:
        raise FolderPickerUnavailable("No folder dialog tool found — install zenity (GNOME) or kdialog (KDE).")
    # A non-zero exit means the dialog was cancelled (also true if it
    # couldn't even open, e.g. no display — nothing to pick either way).
    result = subprocess.run(cmd, capture_output=True, text=True, check=False)
    return result.stdout.strip() or None if result.returncode == 0 else None


def _pick_macos(title: str) -> str | None:
    # The title goes in as an argument of the script, not into its text: a quote in it cannot end the string it is in.
    script = ["on run argv", "POSIX path of (choose folder with prompt (item 1 of argv))", "end run"]
    result = subprocess.run(
        ["osascript", *(part for line in script for part in ("-e", line)), title], capture_output=True, text=True, check=False,
    )
    return result.stdout.strip() or None if result.returncode == 0 else None


def _pick_windows(title: str) -> str | None:
    script = (
        "Add-Type -AssemblyName System.Windows.Forms | Out-Null; "
        "$f = New-Object System.Windows.Forms.FolderBrowserDialog; "
        "$f.Description = $env:WILDINTEL_DIALOG_TITLE; "  # the title is a variable, not part of the script's text
        "if ($f.ShowDialog() -eq 'OK') { Write-Output $f.SelectedPath }"
    )
    result = subprocess.run(
        ["powershell", "-NoProfile", "-Command", script], capture_output=True, text=True, check=False,
        env={**os.environ, "WILDINTEL_DIALOG_TITLE": title},
    )
    if result.returncode != 0:
        raise FolderPickerUnavailable(result.stderr.strip() or "Could not open the folder dialog.")
    return result.stdout.strip() or None


def pick_folder(title: str = "Select a folder") -> str | None:
    """The folder the user picked, or None if the dialog was cancelled.

    Raises:
        FolderPickerUnavailable: no native dialog tool is available on this
            platform/machine — the caller should let the user type the path
            instead.
    """
    system = platform.system()
    if system == "Linux":
        return _pick_linux(title)
    if system == "Darwin":
        return _pick_macos(title)
    if system == "Windows":
        return _pick_windows(title)
    raise FolderPickerUnavailable(f"No folder dialog support for {system}.")


def open_folder(path: Path) -> None:
    """Opens `path` in the OS's file manager. This is a local, single-user
    tool: the backend runs on the same machine as the browser using it."""
    if not path.is_dir():
        raise FileNotFoundError(f"{path} is not a directory.")
    system = platform.system()
    command = ["open", str(path)] if system == "Darwin" else ["explorer", str(path)] if system == "Windows" else ["xdg-open", str(path)]
    subprocess.Popen(command, start_new_session=True)
