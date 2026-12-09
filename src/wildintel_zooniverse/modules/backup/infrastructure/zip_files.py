# SPDX-FileCopyrightText: 2026 WildINTEL Project <https://wildintel.eu/>
# SPDX-License-Identifier: GPL-3.0-or-later
# Project: https://github.com/wildintelproject/wildintel-zooniverse
"""The backups as zip files of JSON, built and read in memory: nothing of them is ever extracted to a folder."""
from __future__ import annotations

from collections.abc import Mapping
import io
import json
import zipfile

from wildintel_zooniverse.shared.documents import Document
from wildintel_zooniverse.modules.backup.domain.archive import BackupError
from wildintel_zooniverse.modules.backup.domain.ports import Archives

# Settings and reports are small: more than this once opened is not a backup.
MAX_BYTES = 200 * 1024 * 1024


class ZipArchives(Archives):
    """``Archives`` over ``zipfile``."""

    def pack(self, files: Mapping[str, Mapping[str, object]]) -> bytes:
        """See ``Archives.pack``."""
        buffer = io.BytesIO()
        with zipfile.ZipFile(buffer, "w", zipfile.ZIP_DEFLATED) as zf:
            for name, content in files.items():
                zf.writestr(name, json.dumps(content, indent=2, ensure_ascii=False))
        return buffer.getvalue()

    def unpack(self, data: bytes) -> dict[str, Document]:
        """See ``Archives.unpack``."""
        try:
            with zipfile.ZipFile(io.BytesIO(data)) as zf:
                infos = zf.infolist()
                if sum(info.file_size for info in infos) > MAX_BYTES:
                    raise BackupError("That file is too big to be a backup.")
                if len({info.filename for info in infos}) != len(infos):
                    raise BackupError("That backup has two files with the same name.")
                files = {info.filename: json.loads(zf.read(info).decode("utf-8")) for info in infos}
        except BackupError:
            raise
        except (zipfile.BadZipFile, OSError, ValueError, RuntimeError, NotImplementedError) as exc:
            raise BackupError("That file is not a backup, or it is damaged.") from exc
        if not all(isinstance(content, dict) for content in files.values()):
            raise BackupError("That file is not a backup, or it is damaged.")
        return files
