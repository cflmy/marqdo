#!/usr/bin/env python3
"""Run the commands of an approved public CI plan.

Commands come only from the root-governed plan file, never from user input.
A job that declares a required runtime (CLI binary or stdlib Bundle) fails the
step with ``UNVERIFIED`` when that artifact was not supplied: an unavailable
artifact is never reported as a pass.
"""
from __future__ import annotations

import argparse
import json
import os
import subprocess
import sys
from pathlib import Path


class RunError(Exception):
    pass


def load(path: Path) -> dict:
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as error:
        raise RunError(f"cannot read plan {path}: {error}") from None
    if data.get("schema") != "marqdo.ci-plan":
        raise RunError(f"unexpected plan schema: {data.get('schema')!r}")
    jobs = data.get("jobs")
    if not isinstance(jobs, list) or not jobs:
        raise RunError("plan has no jobs")
    return data


def missing_requires(requires: dict, env: dict[str, str]) -> list[str]:
    missing = []
    if requires.get("cli") and not env.get("MARQDO_BIN"):
        missing.append("cli")
    if requires.get("bundle") and not env.get("MARQDO_STDLIB_DIR"):
        missing.append("bundle")
    return missing


def main(argv: list[str]) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--plan", required=True)
    parser.add_argument("--work-dir", default=".")
    parser.add_argument("--bash", default="bash", help="Bash executable for the runner")
    parser.add_argument("--timeout", type=int, default=1800)
    parser.add_argument("--allow-missing", action="store_true",
                        help="print SKIP instead of failing when a runtime is missing")
    args = parser.parse_args(argv)
    try:
        plan = load(Path(args.plan))
    except RunError as error:
        print(f"run-plan: FAIL: {error}", file=sys.stderr)
        return 1
    env = dict(os.environ)
    env.setdefault("MARQDO_CI_OUT", str(Path(args.work_dir).resolve() / "ci-out"))
    Path(env["MARQDO_CI_OUT"]).mkdir(parents=True, exist_ok=True)
    for job in plan["jobs"]:
        requires = job.get("requires", {})
        missing = missing_requires(requires, env)
        if missing:
            message = (f"UNVERIFIED: {job['component']} ({job['platform']}) requires "
                       f"{', '.join(missing)} but no approved artifact was supplied")
            if args.allow_missing:
                print(message + " - SKIP")
                continue
            print(message, file=sys.stderr)
            return 2
        cwd = Path(args.work_dir).resolve() / job.get("path", "")
        if not cwd.is_dir():
            print(f"run-plan: FAIL: component path missing: {cwd}", file=sys.stderr)
            return 1
        for command in job["commands"]:
            print(f"::group::{job['component']}: {command.get('name', 'step')}")
            print(f"+ {command['run']}", flush=True)
            result = subprocess.run(
                [args.bash, "--noprofile", "--norc", "-c", command["run"]], cwd=cwd, env=dict(
                    env, CI_PLATFORM=job["platform"], MARQDO_COMPONENT=job["component"]),
                timeout=args.timeout,
            )
            print(f"::endgroup::")
            if result.returncode != 0:
                print(f"run-plan: FAIL: {job['component']}:{command.get('name')} "
                      f"exit={result.returncode}", file=sys.stderr)
                return 1
    print("run-plan: PASS")
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
