# SPDX-FileCopyrightText: 2026 WildINTEL Project <https://wildintel.eu/>
# SPDX-License-Identifier: GPL-3.0-or-later
# Project: https://github.com/wildintelproject/wildintel-zooniverse
"""The contract of Camtrap DP packages (CamtrapService) and its port."""
from __future__ import annotations

from abc import ABC, abstractmethod
from collections.abc import Generator, Iterator

from wildintel_zooniverse.modules.camtrapdp.domain.package import CamtrapSelection, Package, PackageSource
from wildintel_zooniverse.modules.camtrapdp.domain.records import PackageSummary
from wildintel_zooniverse.modules.trapper.domain.records import DeploymentSummary
from wildintel_zooniverse.modules.trapper.domain.sampling import DeploymentSelection
from wildintel_zooniverse.modules.trapper.domain.selection import UploadCriteria


class CamtrapService(ABC):
    """All that the module offers. A package's address is downloaded once and kept; inspecting it asks for it again."""

    @abstractmethod
    def inspect(self, source: PackageSource, location: str) -> PackageSummary:
        """Checks the package against the Camtrap DP schema and says what it holds. Raises CamtrapError."""

    @abstractmethod
    def media_license(self, selection: CamtrapSelection) -> str | None:
        """The licence the package gives its media."""

    @abstractmethod
    def selections_stream(self, selection: CamtrapSelection, criteria: UploadCriteria, *, detail: bool = False) -> Iterator[DeploymentSelection]:
        """What the criteria keep of each deployment of the selection. The package is read right away (errors raise here)."""

    @abstractmethod
    def preview_stream(self, selection: CamtrapSelection, criteria: UploadCriteria, *, detail: bool = False) -> Generator[DeploymentSummary, None, None]:
        """The counts of the same, and with `detail` every sequence."""


class Packages(ABC):
    """Packages as files. A package is content from outside: nothing of it is read from beyond its folder."""

    @abstractmethod
    def check(self, source: PackageSource, location: str) -> None:
        """Fetches the package again if it is an address, and validates it. Raises CamtrapError."""

    @abstractmethod
    def read(self, source: PackageSource, location: str) -> Package:
        """Raises CamtrapError."""

    @abstractmethod
    def locate(self, package: Package, file_path: str) -> str | None:
        """The address or the file an image is read from — None if it isn't there, or is outside the package."""
