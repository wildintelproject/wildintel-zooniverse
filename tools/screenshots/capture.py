# SPDX-FileCopyrightText: 2026 WildINTEL Project <https://wildintel.eu/>
# SPDX-License-Identifier: GPL-3.0-or-later
# Project: https://github.com/wildintelproject/wildintel-zooniverse
"""The web manual's screenshots, taken from the built frontend with its
backend faked in the page (mock_api.js) — sample data only: no Trapper, no
Zooniverse, no real account.

    uv run wzcli docs screenshots        # builds the frontend first
    uv run python tools/screenshots/capture.py [NAME …]   # only these

Needs Playwright (the dev group) and Chrome/Chromium: the system's, if
found, else Playwright's own (`uv run playwright install chromium`).
Writes docs/img/screenshots/NAME.png."""
from __future__ import annotations

import functools
import http.server
import re
import shutil
import sys
import threading
from collections.abc import Callable
from pathlib import Path

from playwright.sync_api import Locator, Page, expect, sync_playwright

ROOT = Path(__file__).resolve().parents[2]
DIST = ROOT / "frontend" / "dist"
OUT = ROOT / "docs" / "img" / "screenshots"
MOCK = Path(__file__).with_name("mock_api.js")
VIEWPORT = {"width": 1100, "height": 800}

SHOTS: dict[str, Callable[[Page], None]] = {}


def shot(name: str):
    def register(fn: Callable[[Page], None]):
        SHOTS[name] = fn
        return fn
    return register


def _page_y(locator: Locator, edge: str) -> float:
    return locator.evaluate(f"e => e.getBoundingClientRect().{edge} + window.scrollY")


def save(page: Page, name: str, *, top: Locator | None = None, bottom: Locator | None = None) -> None:
    """The whole page — or, for a long one, from top's element to bottom's."""
    page.wait_for_timeout(300)
    path = OUT / f"{name}.png"
    if top is None and bottom is None:
        page.screenshot(path=path, full_page=True)
    else:
        y0 = max(0, _page_y(top, "top") - 24) if top else 0
        y1 = _page_y(bottom, "bottom") + 24 if bottom else page.evaluate("document.documentElement.scrollHeight")
        page.screenshot(path=path, full_page=True, clip={"x": 0, "y": y0, "width": VIEWPORT["width"], "height": y1 - y0})
    print(f"  {name}.png")


def heading(page: Page, text: str) -> Locator:
    """A step heading — its accessible name starts with the step's number."""
    return page.get_by_role("heading", name=re.compile(rf"^(\d+\.?\s*)?{re.escape(text)}(\s*Completed)?$")).first


# ── Pages ─────────────────────────────────────────────────────────────────────

def start(page: Page) -> None:
    page.goto("/")


@shot("welcome")
def welcome(page: Page) -> None:
    start(page)
    expect(page.get_by_role("button", name="Get Started")).to_be_visible()
    save(page, "welcome")


@shot("unfinished-runs")
def unfinished_runs(page: Page) -> None:
    page.add_init_script("window.__mock.sessions = window.__mock.unfinished")
    page.goto("/")
    expect(page.get_by_role("heading", name="Unfinished runs")).to_be_visible()
    save(page, "unfinished-runs")


def to_task(page: Page) -> None:
    start(page)
    page.get_by_role("button", name="Get Started").click()
    expect(page.get_by_text("What do you want to do?")).to_be_visible()


@shot("task")
def task(page: Page) -> None:
    to_task(page)
    save(page, "task")


@shot("quick-guide")
def quick_guide(page: Page) -> None:
    to_task(page)
    page.get_by_role("button", name="Quick guide").click()
    expect(page.get_by_role("dialog", name="Quick guide")).to_be_visible()
    save(page, "quick-guide")


def to_images(page: Page) -> None:
    to_task(page)
    page.get_by_text("Upload images to Zooniverse").click()
    page.get_by_text("Trapper Instance").click()
    pick_trapper(page)


@shot("step-images")
def step_images(page: Page) -> None:
    to_images(page)
    save(page, "step-images")


@shot("step-package")
def step_package(page: Page) -> None:
    to_task(page)
    page.get_by_text("Upload images to Zooniverse").click()
    page.get_by_role("button", name=re.compile("Camtrap DP package")).click()
    page.get_by_label("Folder of the package").fill("/home/user/datasets/donana-2024")
    page.get_by_role("button", name="Load package").click()
    expect(page.get_by_text("Valid Camtrap DP")).to_be_visible()
    save(page, "step-package")


def to_filters(page: Page) -> None:
    to_images(page)
    page.get_by_role("button", name="Next").click()
    expect(page.get_by_text("Choose which images to upload")).to_be_visible()


@shot("step-filters")
def step_filters(page: Page) -> None:
    to_filters(page)
    page.get_by_role("button", name="Analyze sequences").click()
    expect(page.get_by_text("Total", exact=True)).to_be_visible()
    page.get_by_text("R0033-DONA_0001_A").last.click()
    save(page, "step-filters")


def to_zooniverse(page: Page) -> None:
    to_filters(page)
    page.get_by_role("button", name="Next").click()
    expect(page.get_by_text("Where to upload them")).to_be_visible()
    pick(page, "European Camera Trap Project")


@shot("step-zooniverse")
def step_zooniverse(page: Page) -> None:
    to_zooniverse(page)
    save(page, "step-zooniverse")


def to_upload(page: Page) -> None:
    to_zooniverse(page)
    page.get_by_role("button", name="Next").click()
    expect(page.get_by_role("heading", name="Review and upload")).to_be_visible()


@shot("step-upload")
def step_upload(page: Page) -> None:
    to_upload(page)
    save(page, "step-upload")


@shot("upload-running")
def upload_running(page: Page) -> None:
    to_upload(page)
    page.get_by_role("button", name="Upload to Zooniverse").click()
    page.get_by_role("button", name="Yes, upload").click()
    expect(page.get_by_label("R0033-DONA_0007_B in progress")).to_be_visible()
    save(page, "upload-running")


@shot("upload-done")
def upload_done(page: Page) -> None:
    to_upload(page)
    page.evaluate("window.__mock.finishUpload = true")
    page.get_by_role("button", name="Upload to Zooniverse").click()
    page.get_by_role("button", name="Yes, upload").click()
    expect(page.get_by_role("button", name="Upload more images")).to_be_visible()
    save(page, "upload-done")


@shot("settings")
def settings(page: Page) -> None:
    start(page)
    page.get_by_role("button", name="Settings").click()
    page.get_by_role("navigation", name="Settings sections").get_by_text("Trapper").click()
    save(page, "settings")


def choose(page: Page, label: str, option: str | re.Pattern) -> None:
    """A dropdown that can be typed in: open it, pick the option."""
    page.get_by_label(label, exact=True).click()
    page.get_by_role("option", name=option).first.click()


def pick_project(page: Page) -> None:
    """The Zooniverse project, from the table of the account's projects (labels)."""
    pick(page, "European Camera Trap Project")


def pick(page: Page, name: str | re.Pattern) -> None:
    """A label of a table of labels: press it to pick it."""
    page.get_by_role("button", name=re.compile(rf"^Pick {name.pattern if isinstance(name, re.Pattern) else re.escape(name)}")).first.click()


def to_classifications(page: Page) -> None:
    to_task(page)
    page.get_by_text("Retrieve classifications").click()
    expect(page.get_by_role("heading", name="Zooniverse project")).to_be_visible()


def classifications_zooniverse(page: Page) -> None:
    to_classifications(page)
    pick_project(page)
    choose(page, "Workflow", re.compile("Species identification \\(#29186\\)"))
    expect(page.get_by_text("Use the available export")).to_be_visible()


def pick_trapper(page: Page) -> None:
    """A Trapper selection form on the page (the saved account): pick R0033."""
    # The research project is the default one (the selector at the top): it is not asked here.
    pick(page, "Doñana 2024")
    pick(page, "R0033")
    expect(page.get_by_text("6 of 6 deployments selected")).to_be_visible()


def classifications_trapper(page: Page) -> None:
    classifications_zooniverse(page)
    page.get_by_role("button", name="Continue to Trapper deployments", exact=True).click()
    pick_trapper(page)


@shot("classifications-zooniverse")
def classifications_zooniverse_shot(page: Page) -> None:
    classifications_zooniverse(page)
    save(page, "classifications-zooniverse", top=heading(page, "Zooniverse project"),
         bottom=page.get_by_role("button", name="Continue to Trapper deployments", exact=True))


@shot("classifications-trapper")
def classifications_trapper_shot(page: Page) -> None:
    classifications_trapper(page)
    save(page, "classifications-trapper", top=heading(page, "Trapper deployments"),
         bottom=page.get_by_role("button", name="Continue to export", exact=True))


def classifications_options(page: Page) -> None:
    classifications_trapper(page)
    page.get_by_role("button", name="Continue to export", exact=True).click()
    expect(page.get_by_role("button", name="Continue to review", exact=True)).to_be_visible()


@shot("classifications-options")
def classifications_options_shot(page: Page) -> None:
    classifications_options(page)
    save(page, "classifications-options", top=heading(page, "Options"),
         bottom=page.get_by_role("button", name="Continue to review", exact=True))


@shot("classifications-review")
def classifications_review(page: Page) -> None:
    classifications_options(page)
    page.get_by_role("button", name="Continue to review", exact=True).click()
    expect(page.get_by_role("button", name="Export classifications", exact=True)).to_be_visible()
    save(page, "classifications-review", top=heading(page, "Review and export"),
         bottom=page.get_by_role("button", name="Export classifications", exact=True))


@shot("export")
def export(page: Page) -> None:
    classifications_options(page)
    page.get_by_role("button", name="Continue to review", exact=True).click()
    page.get_by_role("button", name="Export classifications", exact=True).click()
    expect(page.get_by_role("button", name="Import into Trapper")).to_be_visible()
    save(page, "export", top=heading(page, "Review and export"))


def to_util(page: Page, title: str) -> None:
    to_task(page)
    page.get_by_role("button", name="Utils").click()
    page.get_by_text(title, exact=True).click()


@shot("utils")
def utils(page: Page) -> None:
    to_task(page)
    page.get_by_role("button", name="Utils").click()
    save(page, "utils")


@shot("reports")
def reports(page: Page) -> None:
    # Reports are a section of Settings, in expert mode (the one the sample data is in).
    start(page)
    page.get_by_role("button", name="Settings").click()
    page.get_by_role("navigation", name="Settings sections").get_by_text("Reports").click()
    expect(page.get_by_role("button", name=re.compile("^View"))).not_to_have_count(0)
    save(page, "reports")


@shot("setup")
def setup(page: Page) -> None:
    to_task(page)
    page.get_by_role("button", name="Utils").click()
    page.get_by_text("Initial setup").first.click()
    expect(page.get_by_role("heading", name="Initial setup")).to_be_visible()
    page.get_by_role("button", name="Next").click()
    save(page, "setup")


def pick_subject_set(page: Page, name: str | re.Pattern) -> None:
    pick_project(page)
    choose(page, "Subject set", name)


@shot("download-subject-sets")
def download_subject_sets(page: Page) -> None:
    to_util(page, "Download subject sets")
    pick_project(page)
    page.get_by_text("Pilot — autumn 2025").click()
    page.get_by_text("Doñana_2_R0031_31_2025-12").click()
    page.get_by_role("button", name="Continue to download", exact=True).click()
    page.get_by_role("button", name="Download", exact=True).click()
    expect(page.get_by_label("Doñana_2_R0031_31_2025-12 in progress")).to_be_visible()
    save(page, "download-subject-sets", top=heading(page, "Download results"))


@shot("validation")
def validation(page: Page) -> None:
    to_util(page, "Validation & audit")
    pick_subject_set(page, re.compile("#134791"))
    page.get_by_role("button", name="Continue to the checks", exact=True).click()
    pick_trapper(page)
    page.get_by_role("button", name="Run comparison", exact=True).click()
    expect(page.get_by_role("button", name="Download report (JSON)")).to_be_visible()
    save(page, "validation", top=heading(page, "Validation results"))


@shot("update-metadata")
def update_metadata(page: Page) -> None:
    to_util(page, "Update metadata")
    pick_subject_set(page, re.compile("#134791"))
    page.get_by_role("button", name="Continue to Trapper images", exact=True).click()
    pick_trapper(page)
    page.get_by_role("button", name="Continue to review", exact=True).click()
    page.get_by_role("button", name="Run preview", exact=True).click()
    expect(page.get_by_role("button", name="Export report")).to_be_visible()
    save(page, "update-metadata", top=heading(page, "Update results"))


@shot("subjects")
def subjects(page: Page) -> None:
    to_util(page, "Subjects")
    pick_subject_set(page, re.compile("#134791"))
    page.get_by_role("button", name="Continue to the subjects", exact=True).click()
    page.get_by_label("Filter by id", exact=True).fill("98000004, 98000005\n98999999")
    page.get_by_role("button", name="Apply filter", exact=True).click()
    page.get_by_text("Metadata (6 fields)").first.click()
    save(page, "subjects", top=heading(page, "Browse the subjects"))


# ── Main ──────────────────────────────────────────────────────────────────────

def _browser(p):
    chrome = next((c for c in ("google-chrome", "chromium", "chromium-browser") if shutil.which(c)), None)
    return p.chromium.launch(executable_path=shutil.which(chrome) if chrome else None)


def main(names: list[str]) -> None:
    if not (DIST / "index.html").is_file():
        sys.exit("No frontend/dist — build the frontend first (cd frontend && npm run build).")
    unknown = set(names) - SHOTS.keys()
    if unknown:
        sys.exit(f"No such screenshot: {', '.join(sorted(unknown))}. Known: {', '.join(SHOTS)}")
    OUT.mkdir(parents=True, exist_ok=True)

    class Handler(http.server.SimpleHTTPRequestHandler):
        def log_message(self, *args) -> None:
            pass

    handler = functools.partial(Handler, directory=str(DIST))
    server = http.server.ThreadingHTTPServer(("127.0.0.1", 0), handler)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    base = f"http://127.0.0.1:{server.server_address[1]}"

    failed: list[str] = []
    for stale in OUT.glob("_failed-*.png"):
        stale.unlink()
    with sync_playwright() as p:
        browser = _browser(p)
        for name in names or SHOTS:
            context = browser.new_context(base_url=base, viewport=VIEWPORT, color_scheme="dark", device_scale_factor=1,
                                          locale="en-GB", timezone_id="Europe/Madrid")
            context.add_init_script(path=str(MOCK))
            page = context.new_page()
            page.set_default_timeout(8000)
            page.on("console", lambda m: print(f"    [console] {m.text}") if m.type in ("warning", "error") else None)
            try:
                SHOTS[name](page)
            except Exception as exc:
                failed.append(name)
                page.screenshot(path=OUT / f"_failed-{name}.png", full_page=True)
                print(f"  ✘ {name}: {str(exc).splitlines()[0]}")
            context.close()
        browser.close()
    server.shutdown()
    if failed:
        sys.exit(f"Failed: {', '.join(failed)} — see docs/img/screenshots/_failed-*.png")


if __name__ == "__main__":
    main(sys.argv[1:])
