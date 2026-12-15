#!/usr/bin/env python3
"""Resolve the governed public CI plan for one public repository.

The plan itself (`scripts/public/plan.json`) is owned by the root repository and
is the only approved source of build/test commands.  This script never invents
commands and rejects unknown components or repositories.

It also resolves the published foundation runtime.  The CLI is the only
prerequisite of the dependency graph and must stay consumable without any
ecosystem component.  ``approved-runtimes.json`` therefore records the
published CLI release.  Std lanes additionally declare ``build_bundle`` and
produce their own Bundle from the candidate checkout, so component CI never
waits for an accepted CLI/Bundle pair.  When the registry has no CLI asset for
a platform, the component job fails closed with ``UNVERIFIED`` instead of
pretending to pass.
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

PLAN = Path(__file__).resolve().parent / "plan.json"
RUNTIMES = Path(__file__).resolve().parent / "approved-runtimes.json"
RUNTIMES_SCHEMA = "marqdo.approved-runtimes"
RUNTIMES_SCHEMA_VERSION = 1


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


def load_runtimes(path: Path) -> dict:
    if not path.exists():
        return {"schema": RUNTIMES_SCHEMA, "schema_version": RUNTIMES_SCHEMA_VERSION,
                "state": "blocked", "records": []}
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as error:
        raise PlanError(f"cannot read approved runtimes {path}: {error}") from None
    if data.get("schema") != RUNTIMES_SCHEMA:
        raise PlanError(f"unexpected runtime registry schema: {data.get('schema')!r}")
    if data.get("schema_version") != RUNTIMES_SCHEMA_VERSION:
        raise PlanError(
            f"unexpected runtime registry schema version: {data.get('schema_version')!r}")
    records = data.get("records")
    if records is None:
        records = []
    if not isinstance(records, list):
        raise PlanError("approved-runtimes records must be a list")
    for record in records:
        if not isinstance(record, dict):
            raise PlanError("approved-runtimes record must be an object")
        if record.get("state") not in ("accepted", "withdrawn"):
            raise PlanError(f"invalid runtime record state: {record.get('state')!r}")
    data["records"] = records
    return data


def accepted_runtime(runtimes: dict) -> dict | None:
    """Return the single approved runtime pair, or None when none is accepted."""
    accepted = [record for record in runtimes.get("records", [])
                if record.get("state") == "accepted"]
    if not accepted:
        return None
    current = runtimes.get("current")
    if current:
        for record in accepted:
            if record.get("pair_id") == current:
                return record
    return accepted[-1]


def validate_sha256(value: str, label: str) -> None:
    if not isinstance(value, str) or not value.startswith("sha256:"):
        raise PlanError(f"{label} must be a sha256:<hex> digest")
    digest = value.removeprefix("sha256:")
    if len(digest) != 64 or any(character not in "0123456789abcdef" for character in digest):
        raise PlanError(f"{label} is not a valid sha256 digest")


def runtime_fields(record: dict | None, platform: str, requires: dict) -> dict:
    fields = {
        "cli_url": "", "cli_sha256": "",
        "bundle_url": "", "bundle_sha256": "",
        "runtime_pair_id": "",
        "cli_version": "", "cli_source_sha": "",
        "cli_binary_sha256": "", "cli_worker_sha256": "",
        "bundle_manifest_sha256": "",
    }
    if record is None:
        return fields
    if not requires.get("bundle") and not requires.get("cli"):
        # A self-contained lane consumes no runtime; the registry is irrelevant.
        return fields
    pair_id = record.get("pair_id")
    if not isinstance(pair_id, str) or not pair_id:
        raise PlanError("approved runtime record has no pair_id")
    fields["runtime_pair_id"] = pair_id
    if requires.get("bundle"):
        bundle = record.get("bundle")
        if not isinstance(bundle, dict):
            raise PlanError(f"runtime {pair_id} has requires=bundle but no bundle object")
        url = bundle.get("url")
        digest = bundle.get("sha256")
        if not isinstance(url, str) or not url.startswith("https://"):
            raise PlanError(f"runtime {pair_id} bundle url is not https: {url!r}")
        validate_sha256(digest, f"{pair_id} bundle sha256")
        fields["bundle_url"] = url
        fields["bundle_sha256"] = digest
        manifest = bundle.get("manifest_sha256")
        if manifest is not None:
            validate_sha256(manifest, f"{pair_id} bundle manifest sha256")
            fields["bundle_manifest_sha256"] = manifest
    if requires.get("cli"):
        cli = record.get("cli")
        assets = cli.get("assets") if isinstance(cli, dict) else None
        if not isinstance(assets, list) or not assets:
            raise PlanError(f"runtime {pair_id} has requires=cli but no CLI assets")
        for asset in assets:
            if not isinstance(asset, dict):
                raise PlanError(f"runtime {pair_id} CLI asset must be an object")
            if asset.get("platform") != platform:
                continue
            url = asset.get("url")
            digest = asset.get("sha256")
            if not isinstance(url, str) or not url.startswith("https://"):
                raise PlanError(f"runtime {pair_id} cli url is not https: {url!r}")
            validate_sha256(digest, f"{pair_id} cli {platform} sha256")
            fields["cli_url"] = url
            fields["cli_sha256"] = digest
            fields["cli_version"] = record.get("version", "")
            fields["cli_source_sha"] = record.get("source_sha", "")
            for key, field in (("binary_sha256", "cli_binary_sha256"),
                               ("worker_sha256", "cli_worker_sha256")):
                value = asset.get(key)
                if value is not None:
                    validate_sha256(value, f"{pair_id} cli {key}")
                    fields[field] = value
            return fields
        # No approved asset for this platform: the component job must fail
        # closed (UNVERIFIED) rather than borrow another platform's binary.
        fields["runtime_pair_id"] = pair_id
        return fields
    return fields


def safe_relative(path: str) -> str:
    if path.startswith("/") or "\\" in path or ".." in path.split("/"):
        raise PlanError(f"unsafe plan path: {path!r}")
    return path


def resolve(plan: dict, repository: str, component: str, platform: str | None,
            runtimes: dict | None = None, *, all_platforms: bool = False) -> dict:
    jobs = []
    approved = accepted_runtime(runtimes) if runtimes is not None else None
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
        requires = spec.get("requires", {})
        if not isinstance(requires, dict):
            raise PlanError(f"{identifier}: requires must be an object")
        build_bundle = spec.get("build_bundle", False)
        if not isinstance(build_bundle, bool):
            raise PlanError(f"{identifier}: build_bundle must be a boolean")
        if build_bundle and requires.get("bundle"):
            raise PlanError(
                f"{identifier}: build_bundle lanes build their own Bundle and must "
                "not consume an approved one")
        labels = (platform,) if platform else (platforms if all_platforms else (platforms[0],))
        for label in labels:
            job = {
                "component": identifier,
                "repository": repository,
                "path": path,
                "entry": entry,
                "platform": label,
                "commands": commands,
                "requires": requires,
                "build_bundle": build_bundle,
            }
            job.update(runtime_fields(approved, label, requires))
            jobs.append(job)
    return {"schema": "marqdo.ci-plan", "schema_version": 1,
            "repository": repository, "jobs": jobs}


def main(argv: list[str]) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--repo", required=True, help="public repository name, e.g. marqdo-tool")
    parser.add_argument("--component", default="all")
    parser.add_argument("--platform", default=None)
    parser.add_argument("--all-platforms", action="store_true",
                        help="expand every platform declared by the governed plan")
    parser.add_argument("--plan", default=str(PLAN))
    parser.add_argument("--runtimes", default=str(RUNTIMES),
                        help="approved public runtime registry")
    parser.add_argument("--out", default=None)
    args = parser.parse_args(argv)
    try:
        plan = load_plan(Path(args.plan))
        runtimes = load_runtimes(Path(args.runtimes))
        result = resolve(plan, args.repo, args.component, args.platform, runtimes,
                         all_platforms=args.all_platforms)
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
