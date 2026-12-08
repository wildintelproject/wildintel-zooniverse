"""Puts the backups together (modules.backup).

The settings are still core.config, not a module: KeptConfigs, their side of a backup, is here until they are one."""
from __future__ import annotations

from collections.abc import Callable
from datetime import datetime
from pathlib import Path

from dishka import Provider, Scope, provide

from wildintel_zooniverse.core import config
from wildintel_zooniverse.core.version import current_version
from wildintel_zooniverse.modules.backup.application.use_cases import BackupUseCases
from wildintel_zooniverse.modules.backup.domain import archive as rules
from wildintel_zooniverse.modules.backup.domain.archive import BackupError
from wildintel_zooniverse.modules.backup.domain.ports import BackupService, Kept
from wildintel_zooniverse.modules.backup.infrastructure.reports_kept import KeptReportsOfABackup
from wildintel_zooniverse.modules.backup.infrastructure.zip_files import ZipArchives
from wildintel_zooniverse.modules.reports.domain.ports import ReportsService


def _secret_fields() -> dict[str, list[str]]:
    """The fields the settings mark as secret, by section."""
    return {
        section: [name for name, field in info.annotation.model_fields.items()
                  if isinstance(field.json_schema_extra, dict) and field.json_schema_extra.get("secret")]
        for section, info in config.Settings.model_fields.items()
    }


class KeptConfigs(Kept):
    """The settings files that were written."""

    @staticmethod
    def _path(config_id: str) -> Path:
        if config_id == config.DEFAULT_CONFIG_ID:
            return config.DEFAULT_CONFIG_FILE
        return config.CONFIGS_DIR / f"{config_id}.toml"

    def all(self) -> dict[str, dict]:
        secrets = _secret_fields()
        return {
            info.id: rules.config_for_a_backup(config.load_settings(Path(info.path)).model_dump(mode="json"), secrets)
            for info in config.list_configs() if Path(info.path).is_file()
        }

    def name(self, item_id: str, content: dict) -> str:
        return item_id

    def check(self, item_id: str, content: dict) -> None:
        try:
            config.Settings.model_validate(content)
        except ValueError as exc:
            raise BackupError(f"The config '{item_id}' of that backup is not valid: {exc}") from exc

    def put(self, item_id: str, content: dict) -> Callable[[], None]:
        path = self._path(item_id)
        before = path.read_bytes() if path.is_file() else None

        def undo() -> None:
            if before is None:
                path.unlink(missing_ok=True)
            else:
                path.write_bytes(before)

        try:
            current = config.load_settings(path) if before is not None else config.Settings()
            merged = rules.config_restored(current.model_dump(mode="json"), content, _secret_fields())
            config.save_settings(config.Settings.model_validate(merged), path)
        except Exception:
            undo()
            raise
        return undo


class BackupProvider(Provider):
    scope = Scope.APP

    @provide
    def backups(self, reports: ReportsService) -> BackupService:
        return BackupUseCases(
            ZipArchives(), {"configs": KeptConfigs(), "reports": KeptReportsOfABackup(reports)},
            app_version=current_version, now=datetime.now,
        )
