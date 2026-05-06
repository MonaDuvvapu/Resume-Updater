#!/usr/bin/env python3

from __future__ import annotations

import getpass
import plistlib
import platform
import subprocess
import sys
from pathlib import Path

from _bootstrap import ROOT  # noqa: F401
from resume_pointers.paths import (
    GENERATED_LOG_DIR,
    LAUNCH_AGENT_LABEL,
    LAUNCH_AGENT_PLIST,
    LAUNCH_AGENT_RUN_AT_LOAD,
    LAUNCH_AGENT_SCHEDULE,
    LAUNCH_AGENTS_DIR,
    ensure_directories,
)


def build_launch_agent_payload() -> dict[str, object]:
    python_executable = sys.executable
    runner_script = str((ROOT / "scripts" / "run_daily_if_needed.py").resolve())
    stdout_log = str((GENERATED_LOG_DIR / "launchd_stdout.log").resolve())
    stderr_log = str((GENERATED_LOG_DIR / "launchd_stderr.log").resolve())
    return {
        "Label": LAUNCH_AGENT_LABEL,
        "ProgramArguments": [python_executable, runner_script],
        "WorkingDirectory": str(ROOT.resolve()),
        "RunAtLoad": LAUNCH_AGENT_RUN_AT_LOAD,
        "StartCalendarInterval": [
            {
                "Hour": int(LAUNCH_AGENT_SCHEDULE["hour"]),
                "Minute": int(LAUNCH_AGENT_SCHEDULE["minute"]),
            }
        ],
        "StandardOutPath": stdout_log,
        "StandardErrorPath": stderr_log,
    }


def install_launch_agent(load_now: bool = False) -> tuple[Path, str | None]:
    if platform.system() != "Darwin":
        raise RuntimeError("launchd launch agents are only supported on macOS.")
    ensure_directories()
    LAUNCH_AGENTS_DIR.mkdir(parents=True, exist_ok=True)
    payload = build_launch_agent_payload()
    with LAUNCH_AGENT_PLIST.open("wb") as handle:
        plistlib.dump(payload, handle, sort_keys=False)

    load_error: str | None = None
    if load_now:
        try:
            uid = subprocess.check_output(["id", "-u"], text=True).strip()
            domain = f"gui/{uid}"
            subprocess.run(["launchctl", "bootout", domain, str(LAUNCH_AGENT_PLIST)], check=False)
            subprocess.run(["launchctl", "bootstrap", domain, str(LAUNCH_AGENT_PLIST)], check=True)
            subprocess.run(["launchctl", "enable", f"{domain}/{LAUNCH_AGENT_LABEL}"], check=False)
        except subprocess.CalledProcessError as exc:
            load_error = str(exc)

    return LAUNCH_AGENT_PLIST, load_error


def main() -> int:
    load_now = "--load-now" in sys.argv[1:]
    try:
        plist_path, load_error = install_launch_agent(load_now=load_now)
    except RuntimeError as exc:
        print(str(exc))
        return 1
    print(f"Installed launch agent at {plist_path}")
    print(f"User: {getpass.getuser()}")
    if load_now and load_error:
        print("Launchctl load failed in the current session.")
        print(load_error)
        print("The plist was still written and should be picked up on next login.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
