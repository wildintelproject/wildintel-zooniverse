# SPDX-FileCopyrightText: 2026 WildINTEL Project <https://wildintel.eu/>
# SPDX-License-Identifier: GPL-3.0-or-later
# Project: https://github.com/wildintelproject/wildintel-zooniverse
"""/api/settings — the app's own settings.toml (modules.settings), edited on
the settings page. Passwords never go back to the frontend: each section
says whether one is saved instead, and saving a blank one keeps it."""
import logging
from dataclasses import asdict
from pathlib import Path

from dishka.integrations.fastapi import DishkaSyncRoute, FromDishka
from fastapi import APIRouter, HTTPException
from fastapi.responses import FileResponse
from pydantic import BaseModel, Field

from wildintel_zooniverse.entrypoints.api.api_schemas import DeletedAnswer
from wildintel_zooniverse.modules.settings.infrastructure.api_schemas import (
    BrowseFolderAnswer,
    ConfigInfoAnswer,
    DefaultResearchProjectAnswer,
    OkAnswer,
    SettingsAnswer,
    SettingsBody,
    ShowWelcomeAnswer,
)
from wildintel_zooniverse.modules.settings.domain.models import Settings
from wildintel_zooniverse.modules.settings.domain.ports import SettingsService
from wildintel_zooniverse.modules.settings.domain.rules import BadConfigName, UnknownConfig
from wildintel_zooniverse.shared import desktop, logging_setup

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/api/settings", tags=["settings"], route_class=DishkaSyncRoute)


class NewConfigRequest(BaseModel):
    name: str

_SECTIONS = ("TRAPPER", "ZOONIVERSE")


def _public(service: SettingsService, settings: Settings) -> dict:
    data = service.to_data(settings)
    for section in _SECTIONS:
        data[section]["has_password"] = bool(data[section].pop("user_password"))
    # Read-only: where the log goes, and whether the environment overrides
    # the level set here.
    data["GENERAL"]["log_file"] = str(logging_setup.log_file())
    data["GENERAL"]["log_level_override"] = logging_setup.env_override()
    return data


@router.get("", response_model=SettingsAnswer, response_model_exclude_unset=True)
def get_settings(settings: FromDishka[SettingsService]) -> dict:
    return _public(settings, settings.load())


@router.put("", response_model=SettingsAnswer, response_model_exclude_unset=True)
def save_settings(new: SettingsBody, settings: FromDishka[SettingsService]) -> dict:
    """Replaces every setting — except a password left blank, which keeps
    the saved one. Blank URL/usernames are cleared."""
    record = settings.from_data(new.model_dump())
    settings.replace(record)
    logging_setup.apply_level(logging_setup.effective_level())
    return _public(settings, record)


class ShowWelcomeRequest(BaseModel):
    show: bool


@router.put("/show-welcome", response_model=ShowWelcomeAnswer, response_model_exclude_unset=True)
def set_show_welcome(req: ShowWelcomeRequest, settings: FromDishka[SettingsService]) -> dict:
    """Saves only GENERAL.show_welcome — the welcome page's own tick."""
    settings.set_show_welcome(req.show)
    return {"show_welcome": req.show}


class DefaultResearchProjectRequest(BaseModel):
    pk: int | None = Field(default=None, gt=0)


@router.put("/default-research-project", response_model=DefaultResearchProjectAnswer, response_model_exclude_unset=True)
def set_default_research_project(req: DefaultResearchProjectRequest, settings: FromDishka[SettingsService]) -> dict:
    """Saves only TRAPPER.default_research_project — the header's own selector."""
    settings.set_default_research_project(req.pk)
    return {"default_research_project": req.pk}


class BrowseFolderRequest(BaseModel):
    # None uses the picker's own default title.
    title: str | None = None


@router.post("/browse-folder", response_model=BrowseFolderAnswer, response_model_exclude_unset=True)
def browse_folder(req: BrowseFolderRequest = BrowseFolderRequest()) -> dict:
    """Opens the OS's native folder picker on the machine running the
    backend (always the user's own — see shared.desktop) and
    returns {"path": ...}, or {"path": None} if cancelled."""
    try:
        path = desktop.pick_folder(req.title or "Select a folder")
    except desktop.FolderPickerUnavailable as exc:
        raise HTTPException(501, str(exc)) from exc
    return {"path": path}


@router.get("/log")
def download_log() -> FileResponse:
    """The current log file — to attach to a bug report."""
    path = logging_setup.log_file()
    if not path.is_file():
        raise HTTPException(404, "There's no log file yet.")
    return FileResponse(path, media_type="text/plain", filename=path.name)


@router.delete("/log", response_model=DeletedAnswer, response_model_exclude_unset=True)
def delete_log() -> dict:
    """Deletes the log file and its rotated copies — logging goes on, into a
    new one."""
    return {"deleted": logging_setup.clear_log()}


@router.get("/configs", response_model=list[ConfigInfoAnswer], response_model_exclude_unset=True)
def get_configs(settings: FromDishka[SettingsService]) -> list[dict]:
    """Every settings file the user can switch to, the one in use flagged."""
    return _configs(settings)


def _configs(settings: SettingsService) -> list[dict]:
    return [asdict(c) for c in settings.list_configs()]


@router.post("/configs", response_model=list[ConfigInfoAnswer], response_model_exclude_unset=True)
def add_config(req: NewConfigRequest, settings: FromDishka[SettingsService]) -> list[dict]:
    """Writes a new settings file with the default values (it doesn't become
    the active one) and returns the updated list."""
    try:
        settings.create_config(req.name)
    except BadConfigName as exc:
        raise HTTPException(400, str(exc)) from exc
    return _configs(settings)


@router.post("/configs/{config_id}/activate", response_model=list[ConfigInfoAnswer], response_model_exclude_unset=True)
def activate_config(config_id: str, settings: FromDishka[SettingsService]) -> list[dict]:
    """Makes `config_id` the settings file the whole app reads and saves."""
    try:
        settings.set_active_config(config_id)
    except UnknownConfig as exc:
        raise HTTPException(404, f"There's no config {config_id!r}.") from exc
    return _configs(settings)


def _existing_config_file(settings: SettingsService, config_id: str) -> Path:
    try:
        path = settings.config_file_for(config_id)
    except UnknownConfig as exc:
        raise HTTPException(404, f"There's no config {config_id!r}.") from exc
    if not path.is_file():
        raise HTTPException(404, "There's no settings file yet.")
    return path


@router.get("/configs/{config_id}/download")
def download_config(config_id: str, settings: FromDishka[SettingsService]) -> FileResponse:
    """The settings file itself, as saved — passwords included, since it's a
    backup of the file; it's the user's own file, on their own machine."""
    path = _existing_config_file(settings, config_id)
    return FileResponse(path, media_type="application/toml", filename=path.name)


@router.post("/configs/{config_id}/open-folder", response_model=OkAnswer, response_model_exclude_unset=True)
def open_config_folder(config_id: str, settings: FromDishka[SettingsService]) -> dict:
    """Opens the directory holding that settings file in the OS's file manager."""
    path = _existing_config_file(settings, config_id)
    try:
        desktop.open_folder(path.parent)
    except OSError as exc:  # anything else is a bug: the unforeseen handler logs it
        logger.warning("Could not open the folder %s: %s", path.parent, exc)
        raise HTTPException(500, f"Could not open the folder: {exc}") from exc
    return {"ok": True}
