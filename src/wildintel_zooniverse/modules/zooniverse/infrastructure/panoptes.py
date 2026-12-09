# SPDX-FileCopyrightText: 2026 WildINTEL Project <https://wildintel.eu/>
# SPDX-License-Identifier: GPL-3.0-or-later
# Project: https://github.com/wildintelproject/wildintel-zooniverse
"""Zooniverse through panoptes-client, the library wildintel-tools' ZooniverseClient uses.

panoptes-client keeps "the" connection per thread (Panoptes._local is a threading.local), and FastAPI runs each request
on any thread of its pool — so a client logged in on one thread is useless on the next. Instead, one logged-in client per
set of credentials is kept here, and each call makes it the current one for its own thread (Panoptes is a context manager
for that). An upload's worker threads each get a client of their own (new_client), so they never refresh the same token
at once."""
from __future__ import annotations

import logging
import re
import threading
from collections.abc import Callable, Iterator, Mapping
from contextlib import contextmanager
from email.utils import parsedate_to_datetime
from pathlib import Path

import httpx
import requests
from panoptes_client import Panoptes, Project, Subject, SubjectSet, User, Workflow
from panoptes_client.panoptes import PanoptesAPIException

from wildintel_zooniverse.modules.zooniverse.domain.records import Account, ClassificationsExport, ListedSubject, ProjectInfo, SubjectDetail, SubjectPage, SubjectSetInfo, WorkflowInfo
from wildintel_zooniverse.modules.zooniverse.domain import errors
from wildintel_zooniverse.modules.zooniverse.domain.ports import ZooniverseServer
from wildintel_zooniverse.modules.zooniverse.domain.subjects import EXPORT_DONE_STATES, image_url, subject_file_name
from wildintel_zooniverse.shared.retry import RetryPolicy

logger = logging.getLogger(__name__)

_lock = threading.Lock()
# Logged-in clients, by (username, password).
_clients: dict[tuple[str, str], Panoptes] = {}


# wildintel-tools' own: Zooniverse errors retrying can't fix.
_PERMANENT_KEYWORDS = ("maximum", "quota", "limit", "not authorized", "forbidden")

# Subjects per page when listing a subject set — the API's default is 20.
SUBJECTS_PAGE_SIZE = 100

@contextmanager
def _translated() -> Iterator[None]:
    """panoptes-client's and the network's errors, as the domain's."""
    try:
        yield
    except PanoptesAPIException as exc:
        login = "invalid email or password" in str(exc).lower()
        raise (errors.ZooniverseLoginFailed if login else errors.ZooniverseRefused)(str(exc)) from exc
    except requests.ConnectionError as exc:
        raise errors.ZooniverseUnreachable(str(exc)) from exc
    except requests.Timeout as exc:
        raise errors.ZooniverseTimedOut(str(exc)) from exc
    except requests.RequestException as exc:
        raise errors.ZooniverseNetworkFailed(str(exc)) from exc


def _listing_retryable(exc: BaseException) -> bool:
    """Zooniverse's own server errors and dropped connections — never a 4xx."""
    if isinstance(exc, PanoptesAPIException):
        return re.search(r"status code (5\d\d|429)\b", str(exc)) is not None
    return isinstance(exc, requests.RequestException)


def _file_date(url: str) -> str | None:
    """When the file at the export's URL was made (its Last-Modified), or None
    if it isn't there."""
    try:
        response = httpx.head(url, timeout=20, follow_redirects=True)
        response.raise_for_status()
        modified = response.headers.get("last-modified")
        return parsedate_to_datetime(modified).isoformat() if modified else None
    except (httpx.HTTPError, TypeError, ValueError):
        return None


# Subjects asked for per request when looking them up by id.
LOOKUP_CHUNK = 100


def _subject_dict(subject) -> SubjectDetail:
    raw = getattr(subject, "raw", {}) or {}
    locations = [url for loc in (subject.locations or []) for url in loc.values()]
    return {
        "id": int(subject.id),
        "images": locations,
        "metadata": subject.metadata or {},
        "subject_sets": [int(i) for i in (raw.get("links") or {}).get("subject_sets") or []],
        "created_at": raw.get("created_at"),
    }


class PanoptesServer(ZooniverseServer):
    def __init__(self, listing_policy: Callable[[], RetryPolicy]) -> None:
        """`listing_policy`: how a page that fails to be listed is asked again."""
        self._listing_policy = listing_policy

    @_translated()
    def new_client(self, username: str, password: str) -> Panoptes:
        """A client of its own, logged in — raises ZooniverseLoginFailed on wrong
        credentials."""
        logger.debug("Logging in to Zooniverse as %s", username)
        return Panoptes(username=username, password=password)

    @contextmanager
    def _connected(self, username: str, password: str) -> Iterator[Panoptes]:
        with _lock:
            client = _clients.get((username, password))
            if client is None:
                client = _clients[(username, password)] = self.new_client(username, password)
        with client:
            yield client

    @_translated()
    def test_connection(self, username: str, password: str) -> Account:
        with self._connected(username, password):
            me = User.me()
            return {"ok": True, "login": me.login, "display_name": me.display_name}

    @_translated()
    def list_projects(self, username: str, password: str) -> list[ProjectInfo]:
        """The projects the user can upload to — those they own or collaborate on."""
        with self._connected(username, password):
            projects = Project.where(current_user_roles="owner,collaborator")
            return [
                {"id": int(p.id), "display_name": p.display_name, "slug": p.slug} for p in projects
            ]

    @_translated()
    def list_subject_sets(self, username: str, password: str, project_id: int) -> list[SubjectSetInfo]:
        with self._connected(username, password):
            return [
                {"id": int(s.id), "display_name": s.display_name, "subjects_count": s.set_member_subjects_count}
                for s in SubjectSet.where(project_id=project_id)
            ]

    @_translated()
    def create_subject_set(self, username: str, password: str, project_id: int, name: str) -> int:
        with self._connected(username, password):
            subject_set = SubjectSet()
            subject_set.links.project = project_id
            subject_set.display_name = name
            subject_set.save()
            return int(subject_set.id)

    @_translated()
    def create_subject(self, client: Panoptes, project_id: int, subject_set_id: int, path: Path, metadata: Mapping[str, object]) -> str:
        """Uploads one image as a new subject of the subject set, as
        wildintel-tools does — with the given client (a worker thread's own).
        Returns the subject's id."""
        with client:
            subject = Subject()
            subject.links.project = project_id
            subject.metadata["Filename"] = metadata.get("image_name") or path.name
            # external_id goes in the metadata only: panoptes-client never sends
            # a Subject's own external_id (not one of its _edit_attributes) —
            # wildintel-tools set it to no effect.
            subject.metadata.update(metadata)
            subject.add_location(str(path))
            subject.save()
            SubjectSet.find(subject_set_id).add(subject)
            logger.debug("Subject %s created from %s, in subject set %s", subject.id, path.name, subject_set_id)
            return str(subject.id)

    @_translated()
    def subject_set_info(self, username: str, password: str, subject_set_id: int) -> SubjectSetInfo:
        """Raises:
            ZooniverseRefused: no such subject set (or no access to it).
        """
        with self._connected(username, password):
            s = SubjectSet.find(subject_set_id)
            return {"id": int(s.id), "display_name": s.display_name, "subjects_count": s.set_member_subjects_count}

    def iter_subjects(self, username: str, password: str, subject_set_id: int) -> Iterator[ListedSubject]:
        """A subject set's subjects, page by page as they're iterated — each its
        id, image URL, file name (see subject_file_name) and metadata. A page
        Zooniverse fails to give (a 502, a dropped connection) is asked for
        again, as the settings' retries say, before the listing gives up."""
        with _translated():
            client = self._client_for(username, password)
            policy = self._listing_policy()

            def first_page():
                with client:
                    return Subject.where(subject_set_id=subject_set_id, page_size=SUBJECTS_PAGE_SIZE)

            subjects = policy.call(first_page, retry_if=_listing_retryable, cancel=threading.Event())
            for subject in self._iter_with(client, subjects, policy):
                url = image_url(subject.locations)
                metadata = subject.metadata or {}
                yield {"id": int(subject.id), "url": url, "file_name": subject_file_name(subject.id, metadata, url), "metadata": metadata}

    def _client_for(self, username: str, password: str) -> Panoptes:
        with self._connected(username, password) as client:
            return client

    def _iter_with(self, client: Panoptes, items: Iterator, policy: RetryPolicy | None = None) -> Iterator:
        """Iterates a lazy panoptes listing with `client` current for each page
        fetch — the caller's thread may change between items (a streaming
        response), and panoptes keeps its current client per thread. With a
        policy, a page that fails is asked for again: panoptes only advances
        once it has the next page, so calling next() again repeats the request."""
        iterator = iter(items)
        never = threading.Event()

        def next_item():
            with client:
                return next(iterator)

        while True:
            try:
                item = policy.call(next_item, retry_if=_listing_retryable, cancel=never) if policy else next_item()
            except StopIteration:
                return
            yield item

    @_translated()
    def update_subject_metadata(self, client: Panoptes, subject_id: int, changes: Mapping[str, object]) -> None:
        """Merges `changes` into the subject's metadata — with the given client
        (a worker thread's own). The whole dict is assigned: panoptes-client
        only saves attributes that were set, so changing it in place (as
        wildintel-tools' update_one_metadata does) would save nothing."""
        with client:
            subject = Subject.find(subject_id)
            subject.metadata = {**(subject.metadata or {}), **changes}
            subject.save()
            logger.debug("Subject %s metadata updated: %s", subject_id, ", ".join(changes))

    @_translated()
    def list_workflows(self, username: str, password: str, project_id: int) -> list[WorkflowInfo]:
        with self._connected(username, password):
            return [
                {"id": int(w.id), "display_name": w.display_name, "active": bool(getattr(w, "active", True))}
                 for w in Workflow.where(project_id=project_id)
            ]

    @_translated()
    def workflow_name(self, username: str, password: str, workflow_id: int) -> str:
        """Raises:
            ZooniverseRefused: no such workflow (or no access to it).
        """
        with self._connected(username, password):
            return Workflow.find(workflow_id).display_name

    @_translated()
    def classifications_export(self, username: str, password: str, workflow_id: int, *, strict: bool = False) -> ClassificationsExport | None:
        """The workflow's latest classifications export — or None if it has none
        yet:
          - "state": Zooniverse's, "ready"/"finished" once done — not to be
            trusted alone: it can stay "creating" for days with the file there.
          - "pending": a request that hasn't (as far as "state" says) finished.
          - "updated_at": when the request was made (or finished).
          - "file_date": when the file the "url" points to was made — the
            previous export's while a new one is pending — or None if there is no
            file. The export can be downloaded if it has one.
          - "url": the file's, signed (it expires).
        Zooniverse answers an error when there is none, so by default any API
        error reads as "none yet"; `strict` raises it instead (to tell it from a
        lost login while waiting)."""
        with self._connected(username, password):
            try:
                description = Workflow.find(workflow_id).describe_export("classifications")
            except PanoptesAPIException:
                if strict:
                    raise
                return None
        media = (description.get("media") or [None])[0]
        if not media:
            return None
        state = (media.get("metadata") or {}).get("state")
        url = media.get("src")
        return {
            "state": state,
            "pending": state not in EXPORT_DONE_STATES,
            "updated_at": media.get("updated_at") or media.get("created_at"),
            "file_date": _file_date(url) if url else None,
            "url": url,
        }

    @_translated()
    def generate_classifications_export(self, username: str, password: str, workflow_id: int) -> None:
        """Asks Zooniverse for a new classifications export — it takes a while
        to be ready (see classifications_export)."""
        with self._connected(username, password):
            Workflow.find(workflow_id).generate_export("classifications")

    @_translated()
    def lookup_subjects(self, username: str, password: str, subject_ids: list[int]) -> list[SubjectDetail]:
        """The subjects with these ids — those that exist and the user can see
        (wildintel-tools' subjects command) — LOOKUP_CHUNK per request."""
        ids = list(dict.fromkeys(subject_ids))
        found: list[SubjectDetail] = []
        with self._connected(username, password):
            for start in range(0, len(ids), LOOKUP_CHUNK):
                chunk = ids[start:start + LOOKUP_CHUNK]
                found += [_subject_dict(s) for s in Subject.where(id=",".join(map(str, chunk)), page_size=len(chunk))]
        logger.debug("Looked up %d subject(s): %d found", len(ids), len(found))
        return found

    @_translated()
    def subject_set_page(self, username: str, password: str, subject_set_id: int, page: int, page_size: int) -> SubjectPage:
        """One page of a subject set's subjects, and how many there are."""
        with self._connected(username, password):
            paginator = Subject.where(subject_set_id=subject_set_id, page=page, page_size=page_size)
            # This page's own subjects only — iterating the paginator would go
            # on fetching the next pages.
            subjects = [_subject_dict(paginator.object_class(raw, etag=paginator.etag)) for raw in paginator.object_list]
            meta = paginator.meta or {}
        return {
            "subjects": subjects, "page": int(meta.get("page") or page),
            "page_count": int(meta.get("page_count") or 1), "count": int(meta.get("count") or len(subjects)),
        }

    def write_retryable(self, exc: BaseException) -> bool:
        if isinstance(exc, errors.ZooniverseRefused):
            return not any(kw in str(exc).lower() for kw in _PERMANENT_KEYWORDS)
        return isinstance(exc, errors.ZooniverseNetworkFailed)
