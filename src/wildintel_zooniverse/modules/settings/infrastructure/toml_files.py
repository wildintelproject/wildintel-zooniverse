# SPDX-FileCopyrightText: 2026 WildINTEL Project <https://wildintel.eu/>
# SPDX-License-Identifier: GPL-3.0-or-later
# Project: https://github.com/wildintelproject/wildintel-zooniverse
"""The settings as TOML files of the user's config folder, read with Dynaconf (so a WILDINTEL_ZOONIVERSE_* variable of
the environment overrides a setting) and validated with the schema."""
from __future__ import annotations

import tomllib
from collections.abc import Callable, Mapping
from dataclasses import asdict
from pathlib import Path
from typing import cast

from dynaconf import Dynaconf, loaders
from pydantic import BaseModel, TypeAdapter, ValidationError

from wildintel_zooniverse.modules.settings.domain import rules
from wildintel_zooniverse.modules.settings.domain.models import Settings, SettingsData
from wildintel_zooniverse.modules.settings.domain.ports import SettingsFiles
from wildintel_zooniverse.modules.settings.domain.rules import InvalidSettings
from wildintel_zooniverse.modules.settings.infrastructure.schema import Settings as Schema


def _record(checked: Schema) -> Settings:
    return TypeAdapter(Settings).validate_python(checked.model_dump())


def _checked(settings: Settings) -> Schema:
    return Schema.model_validate(asdict(settings))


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

    def read(self, path: Path, *, environment: bool = True) -> Settings:
        if not path.exists():
            self.write(path, Settings())
        if not environment:
            try:
                return self.from_data(tomllib.loads(path.read_text(encoding="utf-8")))
            except tomllib.TOMLDecodeError as exc:
                raise InvalidSettings([{"loc": (path.name,), "msg": str(exc)}]) from exc
        read = Dynaconf(settings_files=[str(path)], envvar_prefix="WILDINTEL_ZOONIVERSE")
        return self.from_data(read.to_dict())

    def write(self, path: Path, settings: Settings) -> None:
        data = _checked(settings).model_dump(mode="json", exclude_none=True)
        path.parent.mkdir(parents=True, exist_ok=True)
        loaders.toml_loader.write(str(path), data, merge=False)

    def defaults(self) -> Settings:
        return Settings()

    def from_data(self, data: Mapping[str, object]) -> Settings:
        try:
            return _record(Schema.model_validate(data))
        except ValidationError as exc:
            raise InvalidSettings([dict(e) for e in exc.errors(include_url=False, include_context=False, include_input=False)]) from exc

    def to_data(self, settings: Settings) -> SettingsData:
        return _checked(settings).model_dump(mode="json")

    def secret_fields(self) -> dict[str, list[str]]:
        found = {
            section: [name for name, field in cast(type[BaseModel], info.annotation).model_fields.items()
                      if isinstance(field.json_schema_extra, dict) and field.json_schema_extra.get("secret")]
            for section, info in Schema.model_fields.items()
        }
        return {section: names for section, names in found.items() if names}
