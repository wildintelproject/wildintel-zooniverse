# SPDX-FileCopyrightText: 2026 WildINTEL Project <https://wildintel.eu/>
# SPDX-License-Identifier: GPL-3.0-or-later
# Project: https://github.com/wildintelproject/wildintel-zooniverse
"""The rules of a backup: what it holds, which names its files may have and what a config keeps in it.

A backup is a ``.zip`` of JSON files: ``manifest.json``, ``configs/<id>.json`` and, when asked for,
``reports/<id>.json``."""
from __future__ import annotations

from typing import cast
import copy
import re

from wildintel_zooniverse.modules.settings.domain.models import SettingsData
from wildintel_zooniverse.modules.backup.domain.records import BackupManifest

FORMAT = "wildintel-zooniverse-backup"
VERSION = 1
MANIFEST = "manifest.json"
KINDS = ("configs", "reports")
# Folders of one computer, which mean nothing in another.
LOCAL_FIELDS = {"ZOONIVERSE": ["export_output_dir"]}
# No separators, and no dot to start with: a name never leaves its folder.
_ENTRY = re.compile(r"(configs|reports)/([^/\\.\x00][^/\\\x00]{0,200})\.json")


class BackupError(ValueError):
    """Why a backup cannot be read or restored, for the person."""


def entry_name(kind: str, item_id: str) -> str:
    return f"{kind}/{item_id}.json"


def entry_of(name: str) -> tuple[str, str]:
    """Which item a file of a backup is: its kind and id. Raises BackupError for a name no backup has."""
    found = _ENTRY.fullmatch(name)
    if not found:
        raise BackupError(f"That backup has a file that is not part of one: {name}")
    return found.group(1), found.group(2)


def checked_manifest(manifest: object) -> BackupManifest:
    """The manifest of a backup this version can read. Raises BackupError otherwise."""
    if not isinstance(manifest, dict) or manifest.get("format") != FORMAT or not isinstance(manifest.get("version"), int):
        raise BackupError("That file is not a backup of WildINTEL Zooniverse.")
    if manifest["version"] > VERSION:
        raise BackupError("That backup was made by a newer version of the app: update it to restore it.")
    return cast(BackupManifest, manifest)


def config_for_a_backup(settings: SettingsData, secrets: dict[str, list[str]]) -> SettingsData:
    """A copy of a config without its secrets (by section) and the folders of this computer."""
    out = copy.deepcopy(settings)
    for fields in (secrets, LOCAL_FIELDS):
        for section, names in fields.items():
            for name in names:
                out.get(section, {}).pop(name, None)
    return out


def config_restored(current: SettingsData, backed: SettingsData, secrets: dict[str, list[str]]) -> SettingsData:
    """The config of a backup, with the secrets and folders this computer has."""
    out = config_for_a_backup(backed, secrets)
    for fields in (secrets, LOCAL_FIELDS):
        for section, names in fields.items():
            for name in names:
                if name in current.get(section, {}):
                    out.setdefault(section, {})[name] = current[section][name]
    return out
