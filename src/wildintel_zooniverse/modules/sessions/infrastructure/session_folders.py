# SPDX-FileCopyrightText: 2026 WildINTEL Project <https://wildintel.eu/>
# SPDX-License-Identifier: GPL-3.0-or-later
# Project: https://github.com/wildintelproject/wildintel-zooniverse
"""The sessions as folders, one each: session.json, uploaded.jsonl and the cache of the Trapper deployments (apart from
session.json, which is re-read often: a deployment can hold hundreds of thousands of images)."""
from __future__ import annotations

from collections.abc import Mapping, Sequence
import json
import shutil
import threading
from collections.abc import Callable
from pathlib import Path

from wildintel_zooniverse.modules.sessions.domain.records import Manifest, UploadedRecord
from wildintel_zooniverse.shared.documents import Document
from wildintel_zooniverse.modules.sessions.domain.ports import KeptSessions

# the upload's workers write at once
_uploaded_lock = threading.Lock()


class SessionFolders(KeptSessions):
    def __init__(self, folder: Callable[[], Path]) -> None:
        """`folder` is asked each time: the user's folders aren't fixed when the app is put together."""
        self._folder = folder

    def ids(self) -> list[str]:
        root = self._folder()
        return [p.name for p in root.iterdir()] if root.is_dir() else []

    def read(self, task_id: str) -> Manifest | None:
        return self._read(self._folder() / task_id / "session.json")

    def write(self, task_id: str, manifest: Manifest) -> None:
        self._write(self._folder() / task_id / "session.json", json.dumps(manifest, indent=2, ensure_ascii=False))

    def remove(self, task_id: str) -> None:
        shutil.rmtree(self._folder() / task_id, ignore_errors=True)

    def add_uploaded(self, task_id: str, record: UploadedRecord) -> None:
        line = json.dumps(record) + "\n"
        with _uploaded_lock, (self._folder() / task_id / "uploaded.jsonl").open("a", encoding="utf-8") as f:
            f.write(line)

    def uploaded(self, task_id: str) -> list[UploadedRecord]:
        path = self._folder() / task_id / "uploaded.jsonl"
        if not path.is_file():
            return []
        records = []
        for line in path.read_text(encoding="utf-8").splitlines():
            try:
                records.append(json.loads(line))
            except json.JSONDecodeError:  # cut short by a crash
                continue
        return records

    def read_cache(self, task_id: str, deployment_pk: int) -> list[Document] | None:
        return self._read(self._folder() / task_id / "trapper_cache" / f"{deployment_pk}.json")

    def write_cache(self, task_id: str, deployment_pk: int, images: Sequence[Mapping[str, object]]) -> None:
        self._write(self._folder() / task_id / "trapper_cache" / f"{deployment_pk}.json", json.dumps(images))

    @staticmethod
    def _read(path: Path):
        if not path.is_file():
            return None
        try:
            return json.loads(path.read_text(encoding="utf-8"))
        except (json.JSONDecodeError, OSError):
            return None

    @staticmethod
    def _write(path: Path, text: str) -> None:
        path.parent.mkdir(parents=True, exist_ok=True)
        tmp = path.with_name(path.name + ".tmp")
        tmp.write_text(text, encoding="utf-8")
        tmp.replace(path)
