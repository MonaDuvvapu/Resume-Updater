#!/usr/bin/env python3

from __future__ import annotations

from _bootstrap import ROOT  # noqa: F401
from resume_pointers.daily_runner import run_daily_if_needed


def main() -> int:
    result = run_daily_if_needed()
    print(result.summary)
    for item in result.changes:
        print(f"CHANGE: {item}")
    for item in result.errors:
        print(f"ERROR: {item}")
    if result.status == "error":
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
