from .paths import CANONICAL_STORE
from .store import load_json, save_json


PROJECT_EVIDENCE = {
    "hpc-operations": [
        {
            "source": "/Users/sduvvapu/.codex/sessions/2025/12/21/rollout-2025-12-21T13-36-41-019b4269-ff18-7360-9757-8b8d92abc860.jsonl",
            "note": "Session covered GPFS and LDAP/AD integration into the shared operations workflow and requested-for field behavior.",
        },
        {
            "source": "/Users/sduvvapu/.codex/sessions/2026/02/02/rollout-2026-02-02T11-40-02-019c1f70-a665-7a43-abb9-7d9fee993738.jsonl",
            "note": "Session documented ServiceNow history and audit usage for cycle-time and bottleneck analysis.",
        },
    ],
    "gpfslim": [
        {
            "source": "/Users/sduvvapu/.codex/sessions/2026/02/09/rollout-2026-02-09T00-06-28-019c4102-311a-7551-bb0e-a2eca05c9bcc.jsonl",
            "note": "Session covered packaging GPFS functionality as a reusable service for Kubernetes consumers.",
        },
        {
            "source": "/Users/sduvvapu/.codex/sessions/2026/02/16/rollout-2026-02-16T10-11-37-019c6738-bbed-78b3-92b6-e90649c9e908.jsonl",
            "note": "Session covered GSTEST enablement, route behavior, and validation flow.",
        },
        {
            "source": "/Users/sduvvapu/.codex/sessions/2026/04/01/rollout-2026-04-01T09-34-23-019d4977-865b-7250-ad67-c3b608d8c8c3.jsonl",
            "note": "Session covered secret/password update handling for JUDE and GSTEST services.",
        }
    ],
    "Redis Cache": [
        {
            "source": "/Users/sduvvapu/.codex/sessions/2026/03/25/rollout-2026-03-25T11-07-13-019d25c0-0243-7793-8c51-a76a0c5f38bb.jsonl",
            "note": "Session covered selecting cache strategies for a Kubernetes-hosted Node and MongoDB application.",
        },
        {
            "source": "/Users/sduvvapu/.codex/sessions/2026/04/02/rollout-2026-04-02T13-56-29-019d4f8d-d8c8-77c3-93b1-25a8d7f1e4da.jsonl",
            "note": "Session documented reuse of the cache mechanism and follow-on data cleanup tasks.",
        }
    ],
    "lsf-job-analysis-src": [
        {
            "source": "/Users/sduvvapu/.codex/sessions/2026/01/29/rollout-2026-01-29T15-49-14-019c0bbb-5edb-73c3-9541-9b7fa84a4792.jsonl",
            "note": "Session investigated abnormal job-count growth and duplicate records in LSF analytics.",
        },
        {
            "source": "/Users/sduvvapu/.codex/sessions/2026/03/31/rollout-2026-03-31T10-35-59-019d4489-8f8f-7011-ac63-a8182932dd21.jsonl",
            "note": "Session looked at dependency and credential concerns in the analytics service.",
        }
    ],
    "HPC Metrics - Email": [
        {
            "source": "/Users/sduvvapu/.codex/sessions/2026/02/25/rollout-2026-02-25T10-15-11-019c9595-3a9d-7eb2-a5c3-9d7c68000095.jsonl",
            "note": "Session profiled MongoDB collections and mapped reporting KPIs for leadership-facing metrics emails.",
        }
    ],
    "MCP_Gitlab": [
        {
            "source": "/Users/sduvvapu/.codex/sessions/2026/03/27/rollout-2026-03-27T14-14-47-019d30b8-708a-7eb2-97b9-b4a23398d588.jsonl",
            "note": "Session scoped a read-only GitLab MCP design for self-hosted GitLab access.",
        }
    ],
    "MCP_MongoDB": [
        {
            "source": "/Users/sduvvapu/.codex/sessions/2026/03/29/rollout-2026-03-29T18-28-54-019d3bed-cf53-7ee1-8381-1c0eda0cbdcd.jsonl",
            "note": "Session explored exposing MongoDB through MCP for internal retrieval workflows.",
        }
    ],
    "toolbox": [
        {
            "source": "/Users/sduvvapu/.codex/sessions/2026/03/25/rollout-2026-03-25T10-52-01-019d25b2-1527-73f3-b12d-4d4201f50322.jsonl",
            "note": "Session reviewed application slowness and prioritized performance remediation options.",
        }
    ],
    "lsfmetrics_collector": [
        {
            "source": "/Users/sduvvapu/.codex/sessions/2026/01/14/rollout-2026-01-14T10-34-57-019bbd5c-3f28-7c00-9338-1e9bed457291.jsonl",
            "note": "Session explored design considerations for long-running metrics collectors and ServiceNow ingestion.",
        }
    ],
    "test_mcp": [
        {
            "source": "/Users/sduvvapu/.codex/sessions/2026/04/15/rollout-2026-04-15T13-23-13-019d9262-1180-7da3-8ac9-010f9c46a2f3.jsonl",
            "note": "Session tested MCP-driven metrics lookup workflows including GPU-usage questions.",
        }
    ],
    "New project": [
        {
            "source": "/Users/sduvvapu/.codex/sessions/2026/03/19/rollout-2026-03-19T13-58-38-019d0776-c887-7ff0-9e93-d16ee0af839a.jsonl",
            "note": "Session explored MCP value for knowledge-base management.",
        }
    ],
    "Resume Pointers": [
        {
            "source": "/Users/sduvvapu/.codex/sessions/2026/04/17/rollout-2026-04-17T14-49-58-019d9cfe-3602-73c3-900f-a115cff8eb8d.jsonl",
            "note": "Session created and iterated on the career-memory automation and document workflow.",
        }
    ],
}


def augment_canonical_store() -> None:
    canonical = load_json(CANONICAL_STORE)
    notes = canonical["metadata"].setdefault("notes", [])
    note = "Evidence and automation run history are tracked inside this canonical store."
    if note not in notes:
        notes.append(note)

    for role in canonical["resume"]["roles"]:
        for bucket in ("strongest", "supporting", "niche"):
            for item in role.get(bucket, []):
                item["evidence"] = PROJECT_EVIDENCE.get(item["project"], [])

    for project in canonical["project_details"]["projects"]:
        project["evidence"] = PROJECT_EVIDENCE.get(project["name"], [])

    canonical["automation_log"] = {
        "notes": [
            "This section records evidence that the daily automation ran and what it changed.",
            "Use `success`, `partial`, or `error` as statuses.",
            "When possible, record errors even if the rest of the run could not complete cleanly."
        ],
        "automation_id": "resume-pointers-daily",
        "runs": [
            {
                "date": "2026-04-19",
                "status": "success",
                "summary": "Daily automation scanned Codex sessions, found no new substantive project work, refreshed the sources, and regenerated the documents.",
                "changes": [
                    "Refreshed source metadata dates to 2026-04-19.",
                    "Regenerated resume-pointer and project-details documents."
                ],
                "errors": []
            },
            {
                "date": "2026-04-20",
                "status": "success",
                "summary": "Daily automation scanned Codex sessions, found no new substantive project work beyond the existing resume-planning thread, refreshed all tracked sources, and regenerated all documents.",
                "changes": [
                    "Refreshed resume, project-details, and skills-topics source metadata dates to 2026-04-20.",
                    "Regenerated all three primary Word documents."
                ],
                "errors": []
            }
        ]
    }

    canonical["source_checkpoints"] = canonical.get(
        "source_checkpoints",
        {
            "notes": [
                "This section records the last imported timestamp per source so daily scans can stay incremental.",
                "Source checkpoints should advance only after successful imports from that source.",
            ],
            "sources": {},
        },
    )

    save_json(CANONICAL_STORE, canonical)
