#!/usr/bin/env python3
"""Resolve the governed public CI plan for one public repository.

The plan itself (`scripts/public/plan.json`) is owned by the root repository and
is the only approved source of build/test commands.  This script never invents
commands and rejects unknown components or repositories.
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

PLAN = Path(__file__).resolve().parent / "plan.json"


class PlanError(Exception):
    pass


def load_plan(path: Path) -> dict:
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as error:
        raise PlanError(f"cannot read plan {path}: {error}") from None
    if data.get("schema") != "marqdo.public-ci-plan":
        raise PlanError(f"unexpected plan schema: {data.get('schema')!r}")
    if data.get("schema_version") != 1:
        raise PlanError(f"unexpected plan schema version: {data.get('schema_version')!r}")
    components = data.get("components")
    if not isinstance(components, dict) or not components:
        raise PlanError("plan has no components")
    return data


def safe_relative(path: str) -> str:
    if path.startswith("/") or "\\" in path or ".." in path.split("/"):
        raise PlanError(f"unsafe plan path: {path!r}")
    return path


def resolve(plan: dict, repository: str, component: str, platform: str | None) -> dict:
    jobs = []
    selected = [
        (identifier, spec)
        for identifier, spec in sorted(plan["components"].items())
        if spec.get("repository") == repository
        and (component in ("", "all") or identifier == component)
    ]
    if not selected:
        raise PlanError(f"no planned component for {repository!r} (component={component!r})")
    for identifier, spec in selected:
        path = safe_relative(spec.get("path", ""))
        entry = spec.get("entry", "")
        if not entry:
            raise PlanError(f"{identifier}: plan entry is missing")
        platforms = spec.get("platforms") or ["ubuntu-24.04"]
        if platform and platform not in platforms:
            raise PlanError(
                f"{identifier}: platform {platform!r} is not approved (allowed {platforms})")
        commands = spec.get("commands")
        if not isinstance(commands, list) or not commands:
            raise PlanError(f"{identifier}: plan has no commands")
        for command in commands:
            if not isinstance(command, dict) or not command.get("run"):
                raise PlanError(f"{identifier}: invalid command entry {command!r}")
        for label in (platform or platforms[0],):
            jobs.append({
                "component": identifier,
                "repository": repository,
                "path": path,
                "entry": entry,
                "platform": label,
                "commands": commands,
                "requires": spec.get("requires", {}),
            })
    return {"schema": "marqdo.ci-plan", "schema_version": 1,
            "repository": repository, "jobs": jobs}


def main(argv: list[str]) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--repo", required=True, help="public repository name, e.g. marqdo-tool")
    parser.add_argument("--component", default="all")
    parser.add_argument("--platform", default=None)
    parser.add_argument("--plan", default=str(PLAN))
    parser.add_argument("--out", default=None)
    args = parser.parse_args(argv)
    try:
        result = resolve(load_plan(Path(args.plan)), args.repo, args.component, args.platform)
    except PlanError as error:
        print(f"plan: FAIL: {error}", file=sys.stderr)
        return 1
    text = json.dumps(result, ensure_ascii=False, indent=2) + "\n"
    if args.out:
        Path(args.out).write_text(text, encoding="utf-8")
    print(text, end="")
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
