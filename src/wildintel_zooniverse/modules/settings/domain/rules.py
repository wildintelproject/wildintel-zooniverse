"""The rules of the settings: naming a config and what saving keeps of what was saved."""
from __future__ import annotations

import re
from collections.abc import Iterable
from typing import Any

DEFAULT_CONFIG_ID = "default"
DEFAULT_CONFIG_NAME = "Default config"
# Cleared when sent blank, rather than saved as an empty text.
BLANK_IS_NONE = ("base_url", "user_name")


class UnknownConfig(KeyError):
    """There is no config with that id."""


class BadConfigName(ValueError):
    """A name a config can't have."""


def new_config_id(name: str, existing: Iterable[str]) -> str:
    """The name made file-name safe, and unique among the existing ones. Raises BadConfigName if it has no letters or
    digits to name a file after."""
    base = re.sub(r"[^a-z0-9]+", "-", name.strip().lower()).strip("-")
    if not base:
        raise BadConfigName("A config needs a name with at least one letter or digit.")
    taken = set(existing)
    config_id, suffix = base, 2
    while config_id in taken:
        config_id, suffix = f"{base}-{suffix}", suffix + 1
    return config_id


def check_names_a_file(config_id: str) -> None:
    """Raises BadConfigName for an id that would name a file outside the configs folder."""
    if not config_id or config_id.startswith(".") or any(c in config_id for c in "/\\:\0"):
        raise BadConfigName(f"{config_id!r} can't name a config.")


def keep_what_is_saved(new: Any, saved: Any, secrets: dict[str, list[str]]) -> None:
    """Before saving what the settings page sends: a secret left blank keeps the saved one, and a blank URL or user name
    becomes none. `new` is changed in place."""
    for section, names in secrets.items():
        new_section, saved_section = getattr(new, section), getattr(saved, section)
        for name in names:
            if not getattr(new_section, name):
                setattr(new_section, name, getattr(saved_section, name))
        for name in BLANK_IS_NONE:
            if hasattr(new_section, name) and not getattr(new_section, name):
                setattr(new_section, name, None)
