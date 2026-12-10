# SPDX-FileCopyrightText: 2026 WildINTEL Project <https://wildintel.eu/>
# SPDX-License-Identifier: GPL-3.0-or-later
# Project: https://github.com/wildintelproject/wildintel-zooniverse
"""Camtrap DP packages as a source of images: what they hold, and what the upload criteria keep of them."""
from __future__ import annotations

import logging
from collections.abc import Generator, Iterator
from functools import partial

from wildintel_zooniverse.modules.camtrapdp.domain import images
from wildintel_zooniverse.modules.camtrapdp.domain.package import CamtrapError, CamtrapSelection, PackageSource
from wildintel_zooniverse.modules.camtrapdp.domain.ports import CamtrapService, Packages
from wildintel_zooniverse.modules.camtrapdp.domain.records import DeploymentImages, PackageSummary
from wildintel_zooniverse.modules.trapper.domain import sampling
from wildintel_zooniverse.modules.trapper.domain.records import DeploymentSummary
from wildintel_zooniverse.modules.trapper.domain.selection import UploadCriteria

logger = logging.getLogger(__name__)


class CamtrapUseCases(CamtrapService):
    def __init__(self, packages: Packages) -> None:
        self._packages = packages

    def inspect(self, source: PackageSource, location: str) -> PackageSummary:
        self._packages.check(source, location)
        package = self._packages.read(source, location)
        deployments: list[DeploymentImages] = []
        for deployment_id in sorted({m.deployment_id for m in package.media if images.is_image(m)}):
            mine = [m for m in package.media if m.deployment_id == deployment_id and images.is_image(m)]
            deployments.append({
                "deployment_id": deployment_id, "images": len(mine),
                "private": sum(not m.file_public for m in mine),
                "missing": sum(self._packages.locate(package, m.file_path) is None for m in mine),
            })
        if not deployments:
            raise CamtrapError("The package has no images.")
        return {
            "source": source, "location": location, "title": package.title, "media_license": package.media_license,
            "deployments": deployments, "other_media": sum(not images.is_image(m) for m in package.media),
        }

    def media_license(self, selection: CamtrapSelection) -> str | None:
        return self._packages.read(selection.source, selection.location).media_license

    def selections_stream(self, selection: CamtrapSelection, criteria: UploadCriteria, *, detail: bool = False) -> Iterator[sampling.DeploymentSelection]:
        package = self._packages.read(selection.source, selection.location)
        locate = partial(self._packages.locate, package)

        def selections() -> Iterator[sampling.DeploymentSelection]:
            for deployment_id in selection.deployments:
                found = images.candidates(package, deployment_id, include_private=selection.include_private, locate=locate)
                chosen = sampling.select_deployment(deployment_id, found, criteria, detail=detail)
                logger.debug("Deployment %s: %s", deployment_id, chosen.summary())
                yield chosen

        return selections()

    def preview_stream(self, selection: CamtrapSelection, criteria: UploadCriteria, *, detail: bool = False) -> Generator[DeploymentSummary, None, None]:
        selections = self.selections_stream(selection, criteria, detail=detail)

        def summaries() -> Generator[DeploymentSummary, None, None]:
            for chosen in selections:
                summary = chosen.summary()
                if detail:
                    summary["sequence_detail"] = [d.to_dict() for d in chosen.sequences_detail or []]
                yield summary

        return summaries()
