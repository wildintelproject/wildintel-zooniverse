"""What a session is: one wizard run's own record, so it can be resumed.

A writer merges its own section into what is kept, so no phase erases another's. "phase" says how far the run got; only
"done" means it finished, and such a session is removed. Phases of the upload task (Trapper source):

- "selected": the Trapper images to upload are chosen.
- "filtered": the criteria choosing which of them get uploaded are set too.
- "destination": the Zooniverse project and subject set they go to are chosen too.
- "uploading": the upload started and did not finish cleanly yet (stopped, or with failed images).
- "done": every image is uploaded.

A dry run and the media lists do not move the phase. A session never holds credentials.
"""
from __future__ import annotations

import re
import uuid

DONE = "done"
_TASK_ID = re.compile(r"[0-9a-fA-F]{8}(-[0-9a-fA-F]{4}){3}-[0-9a-fA-F]{12}")


def new_task_id() -> str:
    return str(uuid.uuid4())


def is_task_id(task_id: str) -> bool:
    """Whether it is an id this app makes. It names a folder, so nothing else may: ".." would name the one above."""
    return _TASK_ID.fullmatch(task_id) is not None


def selected(existing: dict, *, task_id: str, task: str, source_type: str, selection: dict, now: str) -> dict:
    return {
        **existing, "task_id": task_id, "created_at": existing.get("created_at") or now, "updated_at": now,
        "phase": "selected", "status": "done", "error": None, "task": task, "source_type": source_type,
        "selection": selection,
    }


def changed(existing: dict, now: str, **sections) -> dict:
    return {**existing, "updated_at": now, **sections}


def media_lists(include: list[int] | None, exclude: list[int]) -> dict:
    return {"include": sorted(set(include)) if include is not None else None, "exclude": sorted(set(exclude))}


def newest_first(manifests: list[dict]) -> list[dict]:
    return sorted(manifests, key=lambda m: m.get("updated_at") or m.get("created_at") or "", reverse=True)
