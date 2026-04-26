from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Any

from .build import build_outputs
from .canonical import (
    add_or_update_automation_run,
    add_project_note,
    get_project,
    get_source_checkpoint,
    load_canonical_store,
    save_canonical_store,
    set_last_updated,
    today_iso,
    update_source_checkpoint,
)
from .paths import CANONICAL_STORE, ensure_directories
from .sources import SourceSpec, iter_enabled_sources, scan_source_activities

STARTUP_SENTINEL_CHANGE = "Startup-safe local runner executed."


@dataclass
class DailyRunResult:
    ran: bool
    status: str
    summary: str
    changes: list[str]
    errors: list[str]


def _has_startup_run_today(store: dict[str, Any], run_date: str) -> bool:
    for run in store["automation_log"]["runs"]:
        if run["date"] != run_date:
            continue
        if STARTUP_SENTINEL_CHANGE in run.get("changes", []):
            return True
    return False


def _latest_activity_marker(activities: list[dict[str, Any]]) -> tuple[str, str]:
    if not activities:
        return "", ""
    latest = max(activities, key=lambda item: (item.get("start_time", ""), item.get("transcript_path", "")))
    return str(latest.get("start_time", "")), str(latest.get("transcript_path", ""))


def _import_source_activity(store: dict[str, Any], spec: SourceSpec) -> tuple[int, set[str], set[str]]:
    checkpoint = get_source_checkpoint(store, spec.name)
    since_timestamp = checkpoint["last_seen_timestamp"] if checkpoint else None
    activities = scan_source_activities(spec, since_timestamp=since_timestamp)
    projects_added: set[str] = set()
    projects_updated: set[str] = set()
    imported = 0

    for activity in activities:
        existed = get_project(store, activity["project_name"]) is not None
        note = f"{spec.label} activity on {activity['start_time'][:10]} focused on: {activity['summary']}"
        changed = add_project_note(
            store,
            project_name=activity["project_name"],
            project_path=activity["project_path"],
            section="features",
            note=note,
            summary=spec.summary_template.format(project_name=activity["project_name"]),
            evidence=[{"source": activity["transcript_path"], "note": activity["summary"]}],
        )
        if not existed:
            projects_added.add(activity["project_name"])
        elif changed:
            projects_updated.add(activity["project_name"])
        imported += 1

    if activities:
        if spec.metadata_source_suffix and spec.metadata_source_suffix not in store["metadata"]["source"]:
            store["metadata"]["source"] += spec.metadata_source_suffix
        if spec.metadata_note not in store["metadata"]["notes"]:
            store["metadata"]["notes"].append(spec.metadata_note)
        last_seen_timestamp, last_seen_path = _latest_activity_marker(activities)
        update_source_checkpoint(
            store,
            source_name=spec.name,
            last_seen_timestamp=last_seen_timestamp,
            last_seen_path=last_seen_path,
            imported_count=imported,
            note=spec.checkpoint_note,
        )

    return imported, projects_added, projects_updated


def run_daily_if_needed(store_path: Path = CANONICAL_STORE) -> DailyRunResult:
    ensure_directories()
    run_date = today_iso()
    store = load_canonical_store(store_path)

    if _has_startup_run_today(store, run_date):
        return DailyRunResult(
            ran=False,
            status="skipped",
            summary=f"Startup-safe runner already completed for {run_date}.",
            changes=[],
            errors=[],
        )

    changes: list[str] = [STARTUP_SENTINEL_CHANGE]
    errors: list[str] = []

    try:
        for spec in iter_enabled_sources():
            if spec.base_dir is None:
                changes.append(f"{spec.label} source is enabled but {spec.path_setting} is not configured.")
                continue
            if not spec.base_dir.exists():
                changes.append(f"{spec.label} source path was not found: {spec.base_dir}")
                continue

            imported, projects_added, projects_updated = _import_source_activity(store, spec)
            changes.append(f"Scanned {spec.label} history and processed {imported} activities.")
            if projects_added:
                changes.append(f"Added {spec.label}-backed projects: " + ", ".join(sorted(projects_added)) + ".")
            if projects_updated:
                changes.append(f"Updated {spec.label}-backed evidence for: " + ", ".join(sorted(projects_updated)) + ".")

        summary = "Startup-safe runner refreshed the canonical store, imported configured source activity, and regenerated outputs."
        add_or_update_automation_run(
            store,
            run_date=run_date,
            status="success",
            summary=summary,
            changes=changes,
            errors=errors,
        )
        set_last_updated(store, run_date)
        save_canonical_store(store, store_path)
        build_outputs()
        return DailyRunResult(ran=True, status="success", summary=summary, changes=changes, errors=errors)
    except Exception as exc:
        errors.append(str(exc))
        summary = "Startup-safe runner hit an error before completing the daily refresh."
        add_or_update_automation_run(
            store,
            run_date=run_date,
            status="error",
            summary=summary,
            changes=changes,
            errors=errors,
        )
        set_last_updated(store, run_date)
        save_canonical_store(store, store_path)
        build_outputs()
        return DailyRunResult(ran=True, status="error", summary=summary, changes=changes, errors=errors)
