"""The settings as TOML files of the user's config folder, read with Dynaconf (so a WILDINTEL_ZOONIVERSE_* variable of
the environment overrides a setting) and validated with the schema."""
from __future__ import annotations

from collections.abc import Callable
from pathlib import Path

from dynaconf import Dynaconf, loaders

from wildintel_zooniverse.modules.settings.domain import rules
from wildintel_zooniverse.modules.settings.domain.ports import SettingsFiles
from wildintel_zooniverse.modules.settings.infrastructure.schema import Settings


class TomlSettingsFiles(SettingsFiles):
    def __init__(self, default_file: Callable[[], Path], configs_dir: Callable[[], Path], pointer: Callable[[], Path]) -> None:
        """Each is asked every time: the user's folders aren't fixed when the app is put together."""
        self._default_file, self._configs_dir, self._pointer = default_file, configs_dir, pointer

    def path(self, config_id: str) -> Path:
        return self._default_file() if config_id == rules.DEFAULT_CONFIG_ID else self._configs_dir() / f"{config_id}.toml"

    def extra_ids(self) -> list[str]:
        folder = self._configs_dir()
        return sorted(p.stem for p in folder.glob("*.toml")) if folder.is_dir() else []

    def chosen_id(self) -> str | None:
        try:
            return self._pointer().read_text(encoding="utf-8").strip()
        except OSError:
            return None

    def choose(self, config_id: str) -> None:
        pointer = self._pointer()
        pointer.parent.mkdir(parents=True, exist_ok=True)
        pointer.write_text(config_id, encoding="utf-8")

    def read(self, path: Path) -> Settings:
        if not path.exists():
            self.write(path, Settings())
        read = Dynaconf(settings_files=[str(path)], envvar_prefix="WILDINTEL_ZOONIVERSE")
        return Settings.model_validate(read.to_dict())

    def write(self, path: Path, settings: Settings) -> None:
        path.parent.mkdir(parents=True, exist_ok=True)
        loaders.toml_loader.write(str(path), settings.model_dump(mode="json", exclude_none=True), merge=False)

    def defaults(self) -> Settings:
        return Settings()

    def from_data(self, data: dict) -> Settings:
        return Settings.model_validate(data)

    def to_data(self, settings: Settings) -> dict:
        return settings.model_dump(mode="json")

    def secret_fields(self) -> dict[str, list[str]]:
        found = {
            section: [name for name, field in info.annotation.model_fields.items()
                      if isinstance(field.json_schema_extra, dict) and field.json_schema_extra.get("secret")]
            for section, info in Settings.model_fields.items()
        }
        return {section: names for section, names in found.items() if names}
