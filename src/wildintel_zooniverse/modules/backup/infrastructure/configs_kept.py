# SPDX-FileCopyrightText: 2026 WildINTEL Project <https://wildintel.eu/>
# SPDX-License-Identifier: GPL-3.0-or-later
# Project: https://github.com/wildintelproject/wildintel-zooniverse
"""The configs, as a backup sees them: through the contract of the settings."""
from __future__ import annotations

from collections.abc import Callable
from pathlib import Path
from typing import cast

from wildintel_zooniverse.modules.settings.domain.models import SettingsData
from wildintel_zooniverse.shared.documents import Document
from wildintel_zooniverse.modules.backup.domain import archive as rules
from wildintel_zooniverse.modules.backup.domain.archive import BackupError
from wildintel_zooniverse.modules.backup.domain.ports import Kept
from wildintel_zooniverse.modules.settings.domain.ports import SettingsService


class KeptConfigsOfABackup(Kept):
    """The settings files that were written."""

    def __init__(self, settings: SettingsService) -> None:
        self._settings = settings

    def all(self) -> dict[str, Document]:
        secrets = self._settings.secret_fields()
        return {
            info.id: cast(Document, rules.config_for_a_backup(self._settings.to_data(self._settings.load_saved(Path(info.path))), secrets))
            for info in self._settings.list_configs() if Path(info.path).is_file()
        }

    def name(self, item_id: str, content: Document) -> str:
        return item_id

    def check(self, item_id: str, content: Document) -> None:
        try:
            self._settings.config_path(item_id)
            self._settings.from_data(content)
        except ValueError as exc:
            raise BackupError(f"The config '{item_id}' of that backup is not valid: {exc}") from exc

    def put(self, item_id: str, content: Document) -> Callable[[], None]:
        path = self._settings.config_path(item_id)
        before = path.read_bytes() if path.is_file() else None

        def undo() -> None:
            if before is None:
                path.unlink(missing_ok=True)
            else:
                path.write_bytes(before)

        try:
            current = self._settings.load_saved(path) if before is not None else self._settings.defaults()
            merged = rules.config_restored(self._settings.to_data(current), cast(SettingsData, content), self._settings.secret_fields())
            self._settings.save(self._settings.from_data(merged), path)
        except Exception:
            undo()
            raise
        return undo
