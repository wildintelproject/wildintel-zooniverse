# SPDX-FileCopyrightText: 2026 WildINTEL Project <https://wildintel.eu/>
# SPDX-License-Identifier: GPL-3.0-or-later
# Project: https://github.com/wildintelproject/wildintel-zooniverse
"""FastAPI router — the reports (modules.reports), at /api/reports."""
from dishka.integrations.fastapi import DishkaSyncRoute, FromDishka
from fastapi import APIRouter, HTTPException, Response

from wildintel_zooniverse.modules.reports.domain.ports import BadFormat, ReportError, ReportsService
from wildintel_zooniverse.entrypoints.api.api_schemas import DeletedAnswer, StatusAnswer
from wildintel_zooniverse.modules.reports.infrastructure.api_schemas import ReportAnswer, ReportSummaryAnswer

router = APIRouter(prefix="/api/reports", tags=["reports"], route_class=DishkaSyncRoute)
Reports = FromDishka[ReportsService]


def _read(reports: ReportsService, report_id: str) -> dict:
    try:
        return dict(reports.read(report_id))
    except ReportError as exc:
        raise HTTPException(404, str(exc)) from exc


@router.get("", response_model=list[ReportSummaryAnswer], response_model_exclude_unset=True)
def list_reports(reports: Reports) -> list[dict]:
    """What each report says of itself, newest first."""
    return [dict(summary) for summary in reports.list()]


@router.delete("", response_model=DeletedAnswer, response_model_exclude_unset=True)
def delete_older(older_than_days: int, reports: Reports) -> dict:
    """Deletes the reports older than that many days."""
    if older_than_days < 0:
        raise HTTPException(400, "The days can't be negative.")
    return {"deleted": reports.delete_older_than(older_than_days)}


@router.get("/{report_id}", response_model=ReportAnswer, response_model_exclude_unset=True)
def get_report(report_id: str, reports: Reports) -> dict:
    return _read(reports, report_id)


@router.get("/{report_id}/download")
def download_report(report_id: str, reports: Reports, format: str = "json") -> Response:
    """The report as a file: its own JSON, or a CSV with a row per entry."""
    try:
        body, media_type = reports.as_file(report_id, format)
    except ReportError as exc:
        raise HTTPException(404, str(exc)) from exc
    except BadFormat as exc:
        raise HTTPException(400, str(exc)) from exc
    return Response(body, media_type=media_type, headers={"Content-Disposition": f'attachment; filename="{report_id}.{format}"'})


@router.delete("/{report_id}", response_model=StatusAnswer, response_model_exclude_unset=True)
def delete_report(report_id: str, reports: Reports) -> dict:
    try:
        reports.delete(report_id)
    except ReportError as exc:
        raise HTTPException(404, str(exc)) from exc
    return {"status": "ok"}
