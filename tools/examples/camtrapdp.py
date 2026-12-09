# SPDX-FileCopyrightText: 2026 WildINTEL Project <https://wildintel.eu/>
# SPDX-License-Identifier: GPL-3.0-or-later
# Project: https://github.com/wildintelproject/wildintel-zooniverse
"""Writes examples/camtrapdp: small synthetic Camtrap DP packages, as folders and as zips, to try the upload from a
package. Not real field data: the images are placeholders.

    uv run python tools/examples/camtrapdp.py

Needs ImageMagick (`magick`) for the images and ffmpeg for the one video. Rerunning rewrites everything, the same."""
from __future__ import annotations

import csv
import gzip
import json
import shutil
import subprocess
import zipfile
from dataclasses import dataclass, field
from datetime import datetime, timedelta
from pathlib import Path

OUT = Path(__file__).resolve().parents[2] / "examples" / "camtrapdp"
SCHEMAS = "https://raw.githubusercontent.com/tdwg/camtrap-dp/1.0.2"
PROFILE = f"{SCHEMAS}/camtrap-dp-profile.json"
TZ = "+01:00"
START = datetime(2026, 1, 15)

# Every column of the schema: the validator wants them all in the header, filled or not.
DEPLOYMENT_COLUMNS = [
    "deploymentID", "locationID", "locationName", "latitude", "longitude", "coordinateUncertainty", "deploymentStart", "deploymentEnd",
    "setupBy", "cameraID", "cameraModel", "cameraDelay", "cameraHeight", "cameraDepth", "cameraTilt", "cameraHeading", "detectionDistance",
    "timestampIssues", "baitUse", "featureType", "habitat", "deploymentGroups", "deploymentTags", "deploymentComments",
]
MEDIA_COLUMNS = [
    "mediaID", "deploymentID", "captureMethod", "timestamp", "filePath", "filePublic", "fileName", "fileMediatype", "exifData", "favorite",
    "mediaComments",
]
OBSERVATION_COLUMNS = [
    "observationID", "deploymentID", "mediaID", "eventID", "eventStart", "eventEnd", "observationLevel", "observationType", "cameraSetupType",
    "scientificName", "count", "lifeStage", "sex", "behavior", "individualID", "individualPositionRadius", "individualPositionAngle",
    "individualSpeed", "bboxX", "bboxY", "bboxWidth", "bboxHeight", "classificationMethod", "classifiedBy", "classificationTimestamp",
    "classificationProbability", "observationTags", "observationComments",
]


def stamp(moment: datetime) -> str:
    return moment.strftime("%Y-%m-%dT%H:%M:%S") + TZ


@dataclass
class Package:
    name: str
    title: str
    description: str
    deployments: list[str]
    media: list[dict] = field(default_factory=list)
    observations: list[dict] = field(default_factory=list)
    # media whose file is not written
    without_file: set[str] = field(default_factory=set)
    gzipped: bool = False
    wrapped_zip: bool = False

    def image(self, media_id: str, deployment: str, moment: datetime, *, public: bool = True, species: str | None = "Vulpes vulpes",
              stem: str | None = None) -> None:
        name = f"{stem or media_id}.jpg"
        self.media.append({
            "mediaID": media_id, "deploymentID": deployment, "captureMethod": "activityDetection", "timestamp": stamp(moment),
            "filePath": f"images/{name}", "filePublic": str(public).lower(), "fileName": name, "fileMediatype": "image/jpeg",
        })
        if species:
            self.observations.append({
                "observationID": f"o-{media_id}", "deploymentID": deployment, "mediaID": media_id, "eventStart": stamp(moment),
                "eventEnd": stamp(moment), "observationLevel": "media", "observationType": "animal", "scientificName": species, "count": "1",
            })

    def event(self, event_id: str, deployment: str, start: datetime, end: datetime, kind: str) -> None:
        self.observations.append({
            "observationID": f"o-{event_id}", "deploymentID": deployment, "eventID": event_id, "eventStart": stamp(start),
            "eventEnd": stamp(end), "observationLevel": "event", "observationType": kind,
        })


def write_table(path: Path, columns: list[str], rows: list[dict], *, gzipped: bool) -> None:
    from io import StringIO

    buffer = StringIO()
    writer = csv.DictWriter(buffer, fieldnames=columns, lineterminator="\n", restval="")
    writer.writeheader()
    writer.writerows(rows)
    data = buffer.getvalue().encode()
    if gzipped:
        path.with_name(path.name + ".gz").write_bytes(gzip.compress(data, mtime=0))
    else:
        path.write_bytes(data)


def placeholder(path: Path, label: str, colour: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    subprocess.run(
        ["magick", "-size", "480x360", f"xc:{colour}", "-gravity", "center", "-fill", "white", "-pointsize", "22", "-annotate", "0",
         label, "-strip", "-quality", "70", str(path)],
        check=True,
    )


def write(package: Package) -> Path:
    folder = OUT / package.name
    shutil.rmtree(folder, ignore_errors=True)
    folder.mkdir(parents=True)
    colours = ["#3b6e4a", "#4a5f7a", "#7a5a3b", "#6b4a7a"]
    for i, media in enumerate(package.media):
        if media["mediaID"] in package.without_file:
            continue
        label = f"{media['deploymentID']}  {media['timestamp'][:16].replace('T', ' ')}"
        if media["fileMediatype"].startswith("image/"):
            placeholder(folder / media["filePath"], label, colours[i % len(colours)])
        else:
            (folder / media["filePath"]).parent.mkdir(parents=True, exist_ok=True)
            subprocess.run(["ffmpeg", "-loglevel", "error", "-y", "-f", "lavfi", "-i", "testsrc=size=160x120:rate=5:duration=1",
                            "-pix_fmt", "yuv420p", str(folder / media["filePath"])], check=True)
    deployments = [
        {"deploymentID": d, "locationID": f"loc-{d}", "locationName": f"Example site {d}", "latitude": f"{37.0 + i / 100}",
         "longitude": f"{-6.4 - i / 100}", "coordinateUncertainty": "50", "deploymentStart": stamp(START - timedelta(days=5)),
         "deploymentEnd": stamp(START + timedelta(days=5))}
        for i, d in enumerate(package.deployments)
    ]
    write_table(folder / "deployments.csv", DEPLOYMENT_COLUMNS, deployments, gzipped=package.gzipped)
    write_table(folder / "media.csv", MEDIA_COLUMNS, package.media, gzipped=package.gzipped)
    write_table(folder / "observations.csv", OBSERVATION_COLUMNS, package.observations, gzipped=package.gzipped)
    (folder / "datapackage.json").write_text(json.dumps({
        "resources": [
            {"name": n, "path": f"{n}.csv", "profile": "tabular-data-resource", "format": "csv", "mediatype": "text/csv",
             "encoding": "utf-8", "schema": f"{SCHEMAS}/{n}-table-schema.json"}
            for n in ("deployments", "media", "observations")
        ],
        "profile": PROFILE, "name": f"wildintel-zooniverse-example-{package.name}", "created": "2026-01-20T10:00:00+01:00",
        "title": package.title, "description": package.description + " Synthetic: not real field data, and the images are placeholders.",
        "version": "1.0", "contributors": [{"title": "WildINTEL example", "role": "principalInvestigator"}],
        "project": {"title": "WildINTEL Zooniverse examples", "samplingDesign": "opportunistic", "captureMethod": ["activityDetection"],
                    "individualAnimals": False, "observationLevel": ["media", "event"]},
        "spatial": {"type": "Point", "coordinates": [-6.4, 37.0]},
        "temporal": {"start": "2026-01-15", "end": "2026-01-16"},
        "taxonomic": [{"scientificName": "Vulpes vulpes"}],
        "licenses": [{"name": "CC0-1.0", "scope": "data"}, {"name": "CC-BY-4.0", "scope": "media"}],
    }, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    return folder


def zip_of(folder: Path, destination: Path, *, wrapped: bool) -> None:
    destination.parent.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(destination, "w", zipfile.ZIP_DEFLATED) as zf:
        for file in sorted(p for p in folder.rglob("*") if p.is_file()):
            inside = file.relative_to(folder)
            info = zipfile.ZipInfo(str(Path(folder.name) / inside if wrapped else inside), date_time=(2026, 1, 20, 0, 0, 0))
            info.compress_type = zipfile.ZIP_DEFLATED
            info.external_attr = 0o644 << 16
            zf.writestr(info, file.read_bytes())


def packages() -> list[Package]:
    day = START.replace(hour=6)

    basic = Package("basic", "Basic example", "2 deployments, 5 images, one of them not public.", ["d1", "d2"])
    basic.image("d1-0001", "d1", day, species="Odocoileus virginianus")
    basic.image("d1-0002", "d1", day + timedelta(seconds=35), species="Odocoileus virginianus")
    basic.image("d1-0003", "d1", day + timedelta(hours=15), public=False)
    basic.image("d2-0001", "d2", day + timedelta(days=2, hours=3))
    basic.image("d2-0002", "d2", day + timedelta(days=3, hours=8), species="Turdus merula")

    # Three bursts apart: the middle one holds a person, said by an event (no media says it). Numeric ids, as Trapper's.
    sequences = Package("sequences", "Sequences example", "One deployment, 20 images in 3 bursts; a person in the middle one.", ["d1"])
    n = 1000
    for burst, (hour, count) in enumerate([(6, 8), (12, 4), (18, 8)]):
        first = START.replace(hour=hour)
        for i in range(count):
            n += 1
            sequences.image(str(n), "d1", first + timedelta(seconds=20 * i), species=None if burst == 1 else "Vulpes vulpes")
        if burst == 1:
            sequences.event("e-person", "d1", first - timedelta(seconds=10), first + timedelta(seconds=70), "human")

    private = Package("all-private", "All private example", "Every image is marked as not public: nothing is uploaded unless asked.", ["d1"])
    for i in range(4):
        private.image(f"p-{i + 1}", "d1", day + timedelta(minutes=10 * i), public=False)

    missing = Package("missing-image", "Missing image example", "The table names an image that is not in the package.", ["d1"])
    for i in range(3):
        missing.image(f"m-{i + 1}", "d1", day + timedelta(minutes=10 * i))
    missing.without_file = {"m-2"}

    gz = Package("gzipped-tables", "Gzipped tables example", "The tables come gzipped, as Trapper exports them.", ["d1", "d2"], gzipped=True)
    for i in range(3):
        gz.image(f"g1-{i + 1}", "d1", day + timedelta(minutes=10 * i))
        gz.image(f"g2-{i + 1}", "d2", day + timedelta(days=1, minutes=10 * i))

    mixed = Package("with-video", "With a video example", "A video among the images: it is left out.", ["d1"])
    for i in range(3):
        mixed.image(f"v-{i + 1}", "d1", day + timedelta(minutes=10 * i))
    mixed.media.append({
        "mediaID": "v-clip", "deploymentID": "d1", "captureMethod": "activityDetection", "timestamp": stamp(day + timedelta(hours=1)),
        "filePath": "videos/clip.mp4", "filePublic": "true", "fileName": "clip.mp4", "fileMediatype": "video/mp4",
    })
    return [basic, sequences, private, missing, gz, mixed]


def main() -> None:
    shutil.rmtree(OUT, ignore_errors=True)
    for package in packages():
        folder = write(package)
        # sequences.zip has everything inside one folder, which is allowed; the others have datapackage.json at the root
        zip_of(folder, OUT / "zips" / f"{package.name}.zip", wrapped=package.name == "sequences")
        print(package.name)


if __name__ == "__main__":
    main()
