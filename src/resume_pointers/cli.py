from __future__ import annotations

import argparse
import textwrap
from dataclasses import replace
from pathlib import Path
from typing import Any, Sequence

from .canonical import (
    PROJECT_NOTE_FIELDS,
    ROLE_RANKS,
    SKILL_CATEGORIES,
    add_or_update_automation_run,
    add_project_note,
    add_resume_bullet,
    add_skill_topic,
    get_project,
    get_skill,
    get_source_checkpoint,
    list_automation_runs,
    list_source_checkpoints,
    list_projects,
    list_skills,
    load_canonical_store,
    save_canonical_store,
    search_resume_bullets,
    set_last_updated,
    today_iso,
    update_source_checkpoint,
)
from .config import load_config
from .paths import CANONICAL_STORE, CODEX_HISTORY_DIR, COPILOT_WORKSPACE_STORAGE
from .schema import SchemaValidationError, validate_canonical_store
from .sources import SourceSpec, build_source_spec, scan_source_activities
from .store import load_json


def _update_store(args: argparse.Namespace, updater: Any) -> int:
    store_path = Path(args.store)
    store = load_canonical_store(store_path)
    changed = updater(store)
    if changed:
        set_last_updated(store, today_iso())
        save_canonical_store(store, store_path)
    return 0


def _build_evidence(args: argparse.Namespace, fallback_note: str) -> list[dict[str, str]] | None:
    source = getattr(args, "evidence_source", None)
    if not source:
        return None
    note = getattr(args, "evidence_note", None) or fallback_note
    return [{"source": source, "note": note}]


def _cmd_validate(args: argparse.Namespace) -> int:
    store = Path(args.store)
    try:
        validate_canonical_store(load_json(store))
    except SchemaValidationError as exc:
        print(str(exc))
        return 1
    print(f"Canonical store is valid: {store}")
    return 0


def _cmd_summary(args: argparse.Namespace) -> int:
    store = validate_canonical_store(load_json(Path(args.store)))
    print(f"Owner: {store['metadata']['owner']}")
    print(f"Last updated: {store['metadata']['last_updated']}")
    print(f"Resume roles: {len(store['resume']['roles'])}")
    print(f"Projects: {len(store['project_details']['projects'])}")
    print(f"Skills: {len(store['skills_topics']['skills'])}")
    print(f"Automation runs: {len(store['automation_log']['runs'])}")
    print(f"Source checkpoints: {len(store['source_checkpoints']['sources'])}")
    return 0


def _cmd_build(args: argparse.Namespace) -> int:
    from .build import build_outputs

    build_outputs()
    print("Generated all derived JSON views and Word documents.")
    return 0


def _cmd_augment(args: argparse.Namespace) -> int:
    from .augment import augment_canonical_store

    augment_canonical_store()
    print("Canonical store augmented with evidence and automation log defaults.")
    return 0


def _cmd_list_projects(args: argparse.Namespace) -> int:
    store = validate_canonical_store(load_json(Path(args.store)))
    for project in list_projects(store):
        print(f"{project['name']}\t{project['path']}")
    return 0


def _cmd_list_skills(args: argparse.Namespace) -> int:
    store = validate_canonical_store(load_json(Path(args.store)))
    for skill in list_skills(store):
        print(skill["name"])
    return 0


def _cmd_show_project(args: argparse.Namespace) -> int:
    store = validate_canonical_store(load_json(Path(args.store)))
    project = get_project(store, args.name)
    if not project:
        print(f"Project not found: {args.name}")
        return 1
    print(project["name"])
    print(project["path"])
    print(project["summary"])
    return 0


def _cmd_show_skill(args: argparse.Namespace) -> int:
    store = validate_canonical_store(load_json(Path(args.store)))
    skill = get_skill(store, args.name)
    if not skill:
        print(f"Skill not found: {args.name}")
        return 1
    print(skill["name"])
    print(skill["summary"])
    for category, items in skill["categories"].items():
        print(f"{category}: {len(items)}")
    return 0


def _cmd_search_bullets(args: argparse.Namespace) -> int:
    store = validate_canonical_store(load_json(Path(args.store)))
    results = search_resume_bullets(
        store,
        query=args.query,
        role=args.role,
        rank=args.rank,
        project=args.project,
    )
    if args.limit:
        results = results[: args.limit]
    for item in results:
        print(f"[{item['role']}][{item['rank']}] {item['bullet']} {{{item['project']}}}")
    print(f"Results: {len(results)}")
    return 0


def _cmd_list_runs(args: argparse.Namespace) -> int:
    store = validate_canonical_store(load_json(Path(args.store)))
    for run in list_automation_runs(store):
        print(f"{run['date']}\t{run['status']}\t{run['summary']}")
    return 0


def _cmd_list_checkpoints(args: argparse.Namespace) -> int:
    store = validate_canonical_store(load_json(Path(args.store)))
    checkpoints = list_source_checkpoints(store)
    for source_name in sorted(checkpoints):
        checkpoint = checkpoints[source_name]
        print(
            f"{source_name}\t{checkpoint['last_seen_timestamp']}\t{checkpoint['imported_count']}\t{checkpoint['last_seen_path']}"
        )
    return 0


def _cmd_show_source_paths(args: argparse.Namespace) -> int:
    config = load_config()
    enabled = {item.lower() for item in config["sources"]["enabled"]}
    path_keys = sorted(config["paths"].keys())
    printed: set[str] = set()

    for source_name in sorted(enabled):
        spec = build_source_spec(source_name)
        base_dir = spec.base_dir
        exists = base_dir.exists() if base_dir else False
        path_display = str(base_dir) if base_dir else "(not configured)"
        print(f"{spec.name}\t{spec.adapter}\t{spec.path_setting}\t{path_display}\texists={str(exists).lower()}")
        printed.add(spec.path_setting)

    if args.all_paths:
        for key in path_keys:
            if key in printed:
                continue
            raw_value = config["paths"][key]
            print(f"path:{key}\tconfig\t{key}\t{raw_value}")
    return 0


def _latest_activity_marker(activities: list[dict[str, Any]]) -> tuple[str, str]:
    if not activities:
        return "", ""
    latest = max(activities, key=lambda item: (item.get("start_time", ""), item.get("transcript_path", "")))
    return str(latest.get("start_time", "")), str(latest.get("transcript_path", ""))


def _checkpoint_timestamp(store: dict[str, Any], source_name: str) -> str | None:
    checkpoint = get_source_checkpoint(store, source_name)
    if not checkpoint:
        return None
    return checkpoint.get("last_seen_timestamp") or None


def _resolve_source_spec(source_name: str, *, base_dir: str | None = None) -> SourceSpec:
    spec = build_source_spec(source_name)
    if base_dir:
        return replace(spec, base_dir=Path(base_dir).expanduser().resolve())
    return spec


def _import_source_activities(
    store: dict[str, Any],
    *,
    source_name: str,
    source_label: str,
    activities: list[dict[str, Any]],
    metadata_note: str,
    summary_template: str,
    checkpoint_note: str,
    metadata_source_suffix: str | None = None,
) -> tuple[int, set[str], set[str]]:
    projects_added: set[str] = set()
    projects_updated: set[str] = set()
    imported = 0

    for activity in activities:
        existed = get_project(store, activity["project_name"]) is not None
        note = f"{source_label} activity on {activity['start_time'][:10]} focused on: {activity['summary']}"
        changed = add_project_note(
            store,
            project_name=activity["project_name"],
            project_path=activity["project_path"],
            section="features",
            note=note,
            summary=summary_template.format(project_name=activity["project_name"]),
            evidence=[{"source": activity["transcript_path"], "note": activity["summary"]}],
        )
        if not existed:
            projects_added.add(activity["project_name"])
        elif changed:
            projects_updated.add(activity["project_name"])
        imported += 1

    if activities:
        if metadata_source_suffix and metadata_source_suffix not in store["metadata"]["source"]:
            store["metadata"]["source"] += metadata_source_suffix
        if metadata_note not in store["metadata"]["notes"]:
            store["metadata"]["notes"].append(metadata_note)
        last_seen_timestamp, last_seen_path = _latest_activity_marker(activities)
        update_source_checkpoint(
            store,
            source_name=source_name,
            last_seen_timestamp=last_seen_timestamp,
            last_seen_path=last_seen_path,
            imported_count=imported,
            note=checkpoint_note,
        )

    return imported, projects_added, projects_updated


def _filter_activities(activities: list[dict[str, Any]], projects: list[str]) -> list[dict[str, Any]]:
    if not projects:
        return activities
    project_filter = {item.lower() for item in projects}
    return [item for item in activities if item["project_name"].lower() in project_filter]


def _cmd_scan_source(args: argparse.Namespace) -> int:
    spec = _resolve_source_spec(args.source_name, base_dir=args.base_dir)
    if spec.base_dir is None:
        print(f"Source path is not configured for {spec.name}. Expected config key: paths.{spec.path_setting}")
        return 1

    since_timestamp = args.since
    if args.use_checkpoint:
        store = load_canonical_store(Path(args.store))
        since_timestamp = _checkpoint_timestamp(store, spec.name)

    activities = scan_source_activities(spec, since_timestamp=since_timestamp)
    activities = _filter_activities(activities, args.project)
    for item in activities[: args.limit]:
        print(f"{item['project_name']}\t{item['start_time']}\t{item['transcript_path']}\t{item['summary']}")
    print(f"Source: {spec.name}")
    print(f"Activities: {len(activities)}")
    return 0


def _cmd_import_source(args: argparse.Namespace) -> int:
    spec = _resolve_source_spec(args.source_name, base_dir=args.base_dir)
    if spec.base_dir is None:
        print(f"Source path is not configured for {spec.name}. Expected config key: paths.{spec.path_setting}")
        return 1

    store_path = Path(args.store)
    store = load_canonical_store(store_path)
    since_timestamp = None if args.full_scan else _checkpoint_timestamp(store, spec.name)
    activities = scan_source_activities(spec, since_timestamp=since_timestamp)
    activities = _filter_activities(activities, args.project)

    if not activities:
        if not args.full_scan and since_timestamp:
            print(f"No new {spec.label} activity found after checkpoint {since_timestamp}.")
        else:
            print(f"No {spec.label} activity found.")
        return 0

    imported, projects_added, projects_updated = _import_source_activities(
        store,
        source_name=spec.name,
        source_label=spec.label,
        activities=activities,
        metadata_note=spec.metadata_note,
        summary_template=spec.summary_template,
        checkpoint_note=spec.checkpoint_note,
        metadata_source_suffix=spec.metadata_source_suffix,
    )

    set_last_updated(store, today_iso())
    save_canonical_store(store, store_path)

    print(f"Imported {spec.label} activities: {imported}")
    if projects_added:
        print("Projects added: " + ", ".join(sorted(projects_added)))
    if projects_updated:
        print("Projects updated: " + ", ".join(sorted(projects_updated)))
    checkpoint = get_source_checkpoint(store, spec.name)
    if checkpoint:
        print(f"Checkpoint: {checkpoint['last_seen_timestamp']} {checkpoint['last_seen_path']}")
    return 0


def _cmd_add_run(args: argparse.Namespace) -> int:
    def updater(store: dict[str, Any]) -> bool:
        add_or_update_automation_run(
            store,
            run_date=args.date,
            status=args.status,
            summary=args.summary,
            changes=args.change,
            errors=args.error,
        )
        return True

    _update_store(args, updater)
    print(f"Recorded automation run for {args.date}.")
    return 0


def _cmd_add_bullet(args: argparse.Namespace) -> int:
    def updater(store: dict[str, Any]) -> bool:
        evidence = _build_evidence(args, args.bullet)
        changed = add_resume_bullet(
            store,
            role_name=args.role,
            rank=args.rank,
            project=args.project,
            path=args.path,
            bullet=args.bullet,
            evidence=evidence,
        )
        if not get_project(store, args.project):
            add_project_note(
                store,
                project_name=args.project,
                project_path=args.path,
                section="features",
                note="Project was added from a resume bullet before deeper project notes were captured.",
                summary=args.project_summary,
            )
        return changed

    _update_store(args, updater)
    print(f"Stored bullet under {args.role} / {args.rank}.")
    return 0


def _cmd_add_project_note(args: argparse.Namespace) -> int:
    def updater(store: dict[str, Any]) -> bool:
        evidence = _build_evidence(args, args.note)
        return add_project_note(
            store,
            project_name=args.project,
            project_path=args.path,
            section=args.section,
            note=args.note,
            summary=args.project_summary,
            evidence=evidence,
        )

    _update_store(args, updater)
    print(f"Stored project note under {args.project} / {args.section}.")
    return 0


def _cmd_add_skill_topic(args: argparse.Namespace) -> int:
    def updater(store: dict[str, Any]) -> bool:
        return add_skill_topic(
            store,
            skill_name=args.skill,
            category=args.category,
            topic=args.topic,
            summary=args.skill_summary,
        )

    _update_store(args, updater)
    print(f"Stored skill topic under {args.skill} / {args.category}.")
    return 0


def _cmd_scan_codex(args: argparse.Namespace) -> int:
    args.source_name = "codex"
    return _cmd_scan_source(args)


def _cmd_scan_copilot(args: argparse.Namespace) -> int:
    args.source_name = "copilot"
    return _cmd_scan_source(args)


def _cmd_import_codex(args: argparse.Namespace) -> int:
    args.source_name = "codex"
    return _cmd_import_source(args)


def _cmd_import_copilot(args: argparse.Namespace) -> int:
    args.source_name = "copilot"
    return _cmd_import_source(args)


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="resume-pointers",
        description="Manage the Resume Pointers canonical store, source imports, and generated outputs.",
        epilog=textwrap.dedent(
            """\
            Common examples:
              resume-pointers show-source-paths
              resume-pointers list-checkpoints
              resume-pointers scan-source cursor --use-checkpoint
              resume-pointers import-source claude_code
              resume-pointers scan-codex --use-checkpoint
              resume-pointers import-copilot
              resume-pointers search-bullets gpfs --role "Systems Engineer"

            For help on a specific command:
              resume-pointers <command> --help
            """
        ),
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )
    parser.add_argument(
        "--store",
        default=str(CANONICAL_STORE),
        help="Path to canonical_store.json",
    )
    subparsers = parser.add_subparsers(dest="command", required=True)

    validate = subparsers.add_parser("validate", help="Validate canonical_store.json")
    validate.set_defaults(func=_cmd_validate)

    summary = subparsers.add_parser("summary", help="Show a quick project summary")
    summary.set_defaults(func=_cmd_summary)

    build = subparsers.add_parser("build", help="Regenerate all derived views and documents")
    build.set_defaults(func=_cmd_build)

    augment = subparsers.add_parser("augment", help="Augment canonical store with evidence defaults")
    augment.set_defaults(func=_cmd_augment)

    list_projects = subparsers.add_parser("list-projects", help="List tracked projects")
    list_projects.set_defaults(func=_cmd_list_projects)

    list_skills = subparsers.add_parser("list-skills", help="List tracked skills")
    list_skills.set_defaults(func=_cmd_list_skills)

    show_project = subparsers.add_parser("show-project", help="Show a project summary")
    show_project.add_argument("name", help="Project name")
    show_project.set_defaults(func=_cmd_show_project)

    show_skill = subparsers.add_parser("show-skill", help="Show a skill summary")
    show_skill.add_argument("name", help="Skill name")
    show_skill.set_defaults(func=_cmd_show_skill)

    search_bullets = subparsers.add_parser("search-bullets", help="Search resume bullets")
    search_bullets.add_argument("query", help="Search text")
    search_bullets.add_argument("--role", help="Filter by role name")
    search_bullets.add_argument("--rank", help="Filter by rank: strongest/supporting/niche")
    search_bullets.add_argument("--project", help="Filter by project name")
    search_bullets.add_argument("--limit", type=int, default=10, help="Maximum results to print")
    search_bullets.set_defaults(func=_cmd_search_bullets)

    list_runs = subparsers.add_parser("list-runs", help="List automation runs")
    list_runs.set_defaults(func=_cmd_list_runs)

    list_checkpoints = subparsers.add_parser("list-checkpoints", help="List source checkpoints")
    list_checkpoints.set_defaults(func=_cmd_list_checkpoints)

    show_source_paths = subparsers.add_parser(
        "show-source-paths",
        help="Show configured source paths from config/config.json",
        description="Print enabled sources, their adapter type, config key, resolved path, and whether the path exists.",
    )
    show_source_paths.add_argument(
        "--all-paths",
        action="store_true",
        help="Also print other configured paths that are not source history paths.",
    )
    show_source_paths.set_defaults(func=_cmd_show_source_paths)

    add_run = subparsers.add_parser("add-run", help="Add or update an automation run")
    add_run.add_argument("date", help="Run date in YYYY-MM-DD format")
    add_run.add_argument("status", help="Run status")
    add_run.add_argument("summary", help="Run summary")
    add_run.add_argument("--change", action="append", default=[], help="Change description")
    add_run.add_argument("--error", action="append", default=[], help="Error description")
    add_run.set_defaults(func=_cmd_add_run)

    add_bullet = subparsers.add_parser("add-bullet", help="Add a resume bullet safely")
    add_bullet.add_argument("role", help="Role name")
    add_bullet.add_argument("rank", choices=ROLE_RANKS, help="Role rank bucket")
    add_bullet.add_argument("project", help="Project name")
    add_bullet.add_argument("path", help="Project path")
    add_bullet.add_argument("bullet", help="Resume bullet text")
    add_bullet.add_argument("--project-summary", help="Optional project summary when the project does not exist yet")
    add_bullet.add_argument("--evidence-source", help="Optional evidence source path")
    add_bullet.add_argument("--evidence-note", help="Optional evidence note")
    add_bullet.set_defaults(func=_cmd_add_bullet)

    add_project = subparsers.add_parser("add-project-note", help="Add a project note safely")
    add_project.add_argument("project", help="Project name")
    add_project.add_argument("path", help="Project path")
    add_project.add_argument("section", choices=PROJECT_NOTE_FIELDS, help="Project detail section")
    add_project.add_argument("note", help="Project note text")
    add_project.add_argument("--project-summary", help="Optional project summary when the project does not exist yet")
    add_project.add_argument("--evidence-source", help="Optional evidence source path")
    add_project.add_argument("--evidence-note", help="Optional evidence note")
    add_project.set_defaults(func=_cmd_add_project_note)

    add_skill = subparsers.add_parser("add-skill-topic", help="Add a skill topic safely")
    add_skill.add_argument("skill", help="Skill name")
    add_skill.add_argument("category", choices=SKILL_CATEGORIES, help="Skill category")
    add_skill.add_argument("topic", help="Topic text")
    add_skill.add_argument("--skill-summary", help="Optional summary when the skill does not exist yet")
    add_skill.set_defaults(func=_cmd_add_skill_topic)

    scan_source = subparsers.add_parser(
        "scan-source",
        help="Scan any configured source by name",
        description="Inspect activity for a configured source without changing the canonical store. The source name should match sources.enabled in config/config.json.",
    )
    scan_source.add_argument("source_name", help="Configured source name, for example codex, copilot, cursor, or claude_code")
    scan_source.add_argument("--base-dir", help="Optional source path override for this command")
    scan_source.add_argument("--project", action="append", help="Filter to a project name", default=[])
    scan_source.add_argument("--since", help="Only include activity after this ISO timestamp")
    scan_source.add_argument("--use-checkpoint", action="store_true", help="Use the stored checkpoint for this source")
    scan_source.add_argument("--limit", type=int, default=20, help="Maximum activities to print")
    scan_source.set_defaults(func=_cmd_scan_source)

    import_source = subparsers.add_parser(
        "import-source",
        help="Import any configured source by name",
        description="Import activity for a configured source into the canonical store. By default this is incremental and starts after the saved checkpoint for that source.",
    )
    import_source.add_argument("source_name", help="Configured source name, for example codex, copilot, cursor, or claude_code")
    import_source.add_argument("--base-dir", help="Optional source path override for this command")
    import_source.add_argument("--project", action="append", help="Filter to a project name", default=[])
    import_source.add_argument("--full-scan", action="store_true", help="Ignore the stored checkpoint for this source")
    import_source.set_defaults(func=_cmd_import_source)

    scan_codex = subparsers.add_parser(
        "scan-codex",
        help="Scan local Codex session transcripts",
        description="Inspect Codex activity without changing the canonical store. Use --use-checkpoint to see only activity newer than the saved Codex checkpoint.",
    )
    scan_codex.add_argument(
        "--base-dir",
        default=str(CODEX_HISTORY_DIR),
        help="Codex sessions directory",
    )
    scan_codex.add_argument("--project", action="append", help="Filter to a project name", default=[])
    scan_codex.add_argument("--since", help="Only include activity after this ISO timestamp")
    scan_codex.add_argument("--use-checkpoint", action="store_true", help="Use the stored Codex checkpoint")
    scan_codex.add_argument("--limit", type=int, default=20, help="Maximum activities to print")
    scan_codex.set_defaults(func=_cmd_scan_codex)

    scan_copilot = subparsers.add_parser(
        "scan-copilot",
        help="Scan local GitHub Copilot transcripts",
        description="Inspect Copilot activity without changing the canonical store. Use --use-checkpoint to see only activity newer than the saved Copilot checkpoint.",
    )
    scan_copilot.add_argument(
        "--base-dir",
        default=str(COPILOT_WORKSPACE_STORAGE),
        help="VS Code workspaceStorage directory",
    )
    scan_copilot.add_argument("--project", action="append", help="Filter to a project name", default=[])
    scan_copilot.add_argument("--since", help="Only include activity after this ISO timestamp")
    scan_copilot.add_argument("--use-checkpoint", action="store_true", help="Use the stored Copilot checkpoint")
    scan_copilot.add_argument("--limit", type=int, default=20, help="Maximum activities to print")
    scan_copilot.set_defaults(func=_cmd_scan_copilot)

    import_codex = subparsers.add_parser(
        "import-codex",
        help="Import local Codex session activity into the canonical store",
        description="Import Codex activity into the canonical store. By default this is incremental and starts after the saved Codex checkpoint.",
    )
    import_codex.add_argument(
        "--base-dir",
        default=str(CODEX_HISTORY_DIR),
        help="Codex sessions directory",
    )
    import_codex.add_argument("--project", action="append", help="Filter to a project name", default=[])
    import_codex.add_argument("--full-scan", action="store_true", help="Ignore the stored Codex checkpoint")
    import_codex.set_defaults(func=_cmd_import_codex)

    import_copilot = subparsers.add_parser(
        "import-copilot",
        help="Import local GitHub Copilot transcript activity into the canonical store",
        description="Import Copilot activity into the canonical store. By default this is incremental and starts after the saved Copilot checkpoint.",
    )
    import_copilot.add_argument(
        "--base-dir",
        default=str(COPILOT_WORKSPACE_STORAGE),
        help="VS Code workspaceStorage directory",
    )
    import_copilot.add_argument("--project", action="append", help="Filter to a project name", default=[])
    import_copilot.add_argument("--full-scan", action="store_true", help="Ignore the stored Copilot checkpoint")
    import_copilot.set_defaults(func=_cmd_import_copilot)

    return parser


def main(argv: Sequence[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    return args.func(args)


if __name__ == "__main__":
    raise SystemExit(main())
