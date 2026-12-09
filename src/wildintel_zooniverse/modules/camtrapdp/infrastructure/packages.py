# SPDX-FileCopyrightText: 2026 WildINTEL Project <https://wildintel.eu/>
# SPDX-License-Identifier: GPL-3.0-or-later
# Project: https://github.com/wildintelproject/wildintel-zooniverse
"""Packages on disk: a folder read where it is, or a zip downloaded from an address and kept unpacked. They are checked
with frictionless, the official validator of Camtrap DP."""
from __future__ import annotations

import csv
import gzip
import hashlib
import io
import json
import logging
import shutil
import tempfile
import zipfile
from collections.abc import Callable
from datetime import datetime
from pathlib import Path, PurePosixPath
from typing import TypeVar
from urllib.parse import urlsplit

import httpx
from pydantic import BaseModel, ConfigDict, Field, ValidationError

from wildintel_zooniverse.modules.camtrapdp.domain.package import (
    CamtrapError, Package, PackageMedia, PackageObservation, PackageSource,
)
from wildintel_zooniverse.modules.camtrapdp.domain.ports import Packages

logger = logging.getLogger(__name__)

DATAPACKAGE = "datapackage.json"
PROFILE = "https://raw.githubusercontent.com/tdwg/camtrap-dp/1.0.2/camtrap-dp-profile.json"
TABLES = ("deployments", "media", "observations")
SHOWN_ERRORS = 5


class _MediaRow(BaseModel):
    model_config = ConfigDict(extra="ignore")

    media_id: str = Field(alias="mediaID", min_length=1)
    deployment_id: str = Field(alias="deploymentID", min_length=1)
    timestamp: datetime
    file_path: str = Field(alias="filePath", min_length=1)
    file_public: bool = Field(alias="filePublic")
    media_type: str = Field(alias="fileMediatype", min_length=1)
    file_name: str | None = Field(default=None, alias="fileName")


class _ObservationRow(BaseModel):
    model_config = ConfigDict(extra="ignore")

    deployment_id: str = Field(alias="deploymentID", min_length=1)
    observation_type: str = Field(alias="observationType", min_length=1)
    media_id: str | None = Field(default=None, alias="mediaID")
    start: datetime | None = Field(default=None, alias="eventStart")
    end: datetime | None = Field(default=None, alias="eventEnd")


Row = TypeVar("Row", bound=BaseModel)


def is_url(location: str) -> bool:
    return urlsplit(location).scheme in ("http", "https") and bool(urlsplit(location).netloc)


def frictionless_errors(datapackage: Path) -> list[str]:
    """What the official validator finds wrong; it fetches the schemas the package names."""
    from frictionless import validate  # slow to import, and only needed here

    report = validate(str(datapackage))
    if report.valid:
        return []
    found = [error.message for error in report.errors]
    found += [f"{task.name}: {error.message}" for task in report.tasks for error in task.errors]
    return found or ["it doesn't follow the Camtrap DP schema."]


def _inside(root: Path, relative: str) -> Path | None:
    """The file `relative` names, only if it is within the package: no absolute paths, "..", or links out of it."""
    parts = PurePosixPath(relative).parts
    if not parts or PurePosixPath(relative).is_absolute() or "\\" in relative or ":" in parts[0]:
        return None
    try:
        found = (root / relative).resolve()
        return found if found.is_relative_to(root.resolve()) and found.is_file() else None
    except (OSError, ValueError):
        return None


class DiskPackages(Packages):
    def __init__(self, cache: Callable[[], Path], validate: Callable[[Path], list[str]] = frictionless_errors,
                 http: Callable[[], httpx.Client] | None = None) -> None:
        self._cache = cache
        self._validate = validate
        self._http = http or (lambda: httpx.Client(timeout=httpx.Timeout(120, connect=15), follow_redirects=True))

    # ── where a package is ──

    def _kept(self, url: str) -> Path:
        return self._cache() / hashlib.sha256(url.encode()).hexdigest()[:20]

    @staticmethod
    def _root(folder: Path) -> Path:
        """The folder with datapackage.json: this one, or the only one in it."""
        if (folder / DATAPACKAGE).is_file():
            return folder
        inner = [p for p in folder.iterdir() if p.is_dir() and p.name != "__MACOSX"]
        if len(inner) == 1 and (inner[0] / DATAPACKAGE).is_file():
            return inner[0]
        raise CamtrapError(f"There is no {DATAPACKAGE} in the package.")

    def _folder(self, source: PackageSource, location: str) -> Path:
        if source == "folder":
            folder = Path(location).expanduser()
            if not folder.is_dir():
                raise CamtrapError(f"{location} is not a folder.")
            return self._root(folder)
        kept = self._kept(location)
        if not kept.is_dir():
            self._download(location, kept)
        return self._root(kept)

    def _download(self, url: str, kept: Path) -> None:
        if not is_url(url):
            raise CamtrapError(f"The address must be an http(s) one: {url}")
        kept.parent.mkdir(parents=True, exist_ok=True)
        with tempfile.TemporaryDirectory(prefix=".fetch-", dir=kept.parent) as tmp:
            archive = Path(tmp) / "package.zip"
            try:
                with self._http() as client, client.stream("GET", url) as response:
                    response.raise_for_status()
                    with archive.open("wb") as f:
                        for chunk in response.iter_bytes():
                            f.write(chunk)
            except httpx.HTTPError as exc:
                raise CamtrapError(f"Could not download the package: {exc}") from exc
            if not zipfile.is_zipfile(archive):
                raise CamtrapError("What was downloaded is not a zip: give the address of a zip with the whole package.")
            unpacked = Path(tmp) / "unpacked"
            unpacked.mkdir()
            with zipfile.ZipFile(archive) as zf:
                needed = sum(entry.file_size for entry in zf.infolist())
                if needed > shutil.disk_usage(unpacked).free:
                    raise CamtrapError(f"Not enough free space to unpack the package ({needed / 1e9:.1f} GB).")
                zf.extractall(unpacked)  # zipfile keeps every entry within the folder
            shutil.rmtree(kept, ignore_errors=True)
            unpacked.rename(kept)

    # ── its tables ──

    def _description(self, root: Path) -> dict:
        try:
            data = json.loads((root / DATAPACKAGE).read_text(encoding="utf-8"))
        except (OSError, ValueError) as exc:
            raise CamtrapError(f"{DATAPACKAGE} can't be read: {exc}") from exc
        if not isinstance(data, dict) or not isinstance(data.get("resources"), list):
            raise CamtrapError(f"{DATAPACKAGE} describes no resources.")
        return data

    def _table(self, root: Path, data: dict, name: str) -> tuple[str, bytes]:
        """A table's path, as the package names it without .gz, and its contents unpacked."""
        resource = next((r for r in data["resources"] if isinstance(r, dict) and r.get("name") == name), None)
        path = resource.get("path") if resource else None
        if not isinstance(path, str):
            raise CamtrapError(f"The package has no {name} table in a file of its own.")
        file = _inside(root, path) or _inside(root, path + ".gz")
        if file is None:
            raise CamtrapError(f"The {name} table ({path}) is not a file of the package.")
        content = file.read_bytes()
        if content[:2] == b"\x1f\x8b":  # Trapper exports them gzipped
            content = gzip.decompress(content)
        return path.removesuffix(".gz"), content

    def check(self, source: PackageSource, location: str) -> None:
        if source == "url":
            shutil.rmtree(self._kept(location), ignore_errors=True)
        root = self._folder(source, location)
        data = self._description(root)
        # A copy of the description and the tables alone, unpacked: the original is never changed.
        with tempfile.TemporaryDirectory(prefix="camtrapdp-") as tmp:
            copy = Path(tmp)
            data.setdefault("profile", PROFILE)
            for resource in data["resources"]:
                if not (isinstance(resource, dict) and resource.get("name") in TABLES):
                    continue
                path, content = self._table(root, data, resource["name"])
                (copy / path).parent.mkdir(parents=True, exist_ok=True)
                (copy / path).write_bytes(content)
                resource["path"] = path
                resource.pop("compression", None)
            data["resources"] = [r for r in data["resources"] if isinstance(r, dict) and r.get("name") in TABLES]
            (copy / DATAPACKAGE).write_text(json.dumps(data), encoding="utf-8")
            try:
                errors = self._validate(copy / DATAPACKAGE)
            except Exception as exc:
                raise CamtrapError(f"The package couldn't be validated: {exc}") from exc
        if errors:
            more = f" … and {len(errors) - SHOWN_ERRORS} more" if len(errors) > SHOWN_ERRORS else ""
            raise CamtrapError("Not a valid Camtrap DP: " + " · ".join(errors[:SHOWN_ERRORS]) + more)

    def _rows(self, root: Path, data: dict, name: str, model: type[Row]) -> list[Row]:
        _, content = self._table(root, data, name)
        rows = []
        for number, row in enumerate(csv.DictReader(io.StringIO(content.decode("utf-8-sig"))), start=2):
            try:
                rows.append(model.model_validate({k: v for k, v in row.items() if v not in ("", None)}))
            except ValidationError as exc:
                first = exc.errors()[0]
                raise CamtrapError(f"{name}, line {number}: {'.'.join(map(str, first['loc']))}: {first['msg']}") from exc
        return rows

    def read(self, source: PackageSource, location: str) -> Package:
        root = self._folder(source, location)
        data = self._description(root)
        media = [
            PackageMedia(
                media_id=r.media_id, deployment_id=r.deployment_id, timestamp=r.timestamp, file_path=r.file_path,
                file_public=r.file_public, media_type=r.media_type,
                file_name=r.file_name or PurePosixPath(urlsplit(r.file_path).path).name or r.media_id,
            )
            for r in self._rows(root, data, "media", _MediaRow)
        ]
        observations = [
            PackageObservation(deployment_id=r.deployment_id, observation_type=r.observation_type, media_id=r.media_id,
                               start=r.start, end=r.end)
            for r in self._rows(root, data, "observations", _ObservationRow)
        ]
        licenses = [x for x in data.get("licenses") or [] if isinstance(x, dict) and x.get("scope") == "media"]
        return Package(
            root=str(root), title=str(data.get("title") or data.get("name") or root.name),
            media_license=str(licenses[0].get("path") or licenses[0].get("name")) if licenses else None,
            media=media, observations=observations,
        )

    def locate(self, package: Package, file_path: str) -> str | None:
        if is_url(file_path):
            return file_path
        found = _inside(Path(package.root), file_path)
        return str(found) if found else None
