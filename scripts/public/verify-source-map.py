#!/usr/bin/env python3
"""Verify one projected public repository against its SOURCE_MAP.json.

The public tree is a snapshot, not a governance tree: it must contain no
gitlinks, every registered component directory must exist, and the content
digest recorded in SOURCE_MAP.json must match the actual Git tree.  This is the
gate the authoritative GitHub Actions candidate workflow runs before any build.

Exit 0 = PASS, 1 = violation, 2 = usage/environment error.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import subprocess
import sys
import tomllib
from pathlib import Path

SCHEMA = "marqdo.public-source-map"
SCHEMA_VERSION = 1
FORBIDDEN_MODES = {"160000"}


class Failure(Exception):
    pass


def git(repo: Path, *args: str) -> bytes:
    result = subprocess.run(["git", "-C", str(repo), *args], capture_output=True)
    if result.returncode != 0:
        raise Failure(f"git {' '.join(args)}: {result.stderr.decode(errors='replace').strip()}")
    return result.stdout


def tree_entries(repo: Path) -> dict[str, tuple[str, str]]:
    entries = {}
    for record in git(repo, "ls-tree", "-r", "-z", "HEAD").split(b"\0"):
        if not record:
            continue
        header, raw_path = record.split(b"\t", 1)
        mode, _kind, sha = header.decode().split()
        entries[raw_path.decode("utf-8")] = (mode, sha)
    return entries


def tree_digest(repo: Path, entries: dict[str, tuple[str, str]]) -> str:
    digest = hashlib.sha256()
    for path in sorted(entries):
        mode, sha = entries[path]
        data = git(repo, "cat-file", "blob", sha)
        digest.update(path.encode())
        digest.update(b"\0")
        digest.update(mode.encode())
        digest.update(b"\0")
        digest.update(data)
        digest.update(b"\0")
    return "sha256:" + digest.hexdigest()


def load_json(path: Path) -> dict:
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, UnicodeDecodeError, json.JSONDecodeError) as error:
        raise Failure(f"cannot read {path}: {error}") from None
    if not isinstance(data, dict):
        raise Failure(f"{path} must contain a JSON object")
    return data


def verify(repo_dir: Path, source_map_path: Path) -> dict:
    if not (repo_dir / ".git").exists():
        raise Failure(f"not a Git checkout: {repo_dir}")
    source_map = load_json(source_map_path)
    if source_map.get("schema") != SCHEMA:
        raise Failure(f"unexpected SOURCE_MAP schema: {source_map.get('schema')!r}")
    if source_map.get("schema_version") != SCHEMA_VERSION:
        raise Failure(f"unexpected SOURCE_MAP schema_version: {source_map.get('schema_version')!r}")
    entries = tree_entries(repo_dir)
    gitlinks = sorted(path for path, (mode, _) in entries.items() if mode in FORBIDDEN_MODES)
    if gitlinks:
        raise Failure(f"public tree contains gitlinks: {gitlinks[:5]}")
    declared = source_map.get("projected_tree_digest")
    if not isinstance(declared, str) or not declared.startswith("sha256:"):
        raise Failure("SOURCE_MAP projected_tree_digest is missing or not sha256")
    content = {path: entry for path, entry in entries.items() if path != "SOURCE_MAP.json"}
    actual = tree_digest(repo_dir, content)
    if actual != declared:
        raise Failure(
            f"projected tree digest mismatch: SOURCE_MAP {declared} != actual {actual}")
    components = source_map.get("components")
    if not isinstance(components, list) or not components:
        raise Failure("SOURCE_MAP has no components")
    seen_ids, seen_paths = set(), set()
    catalog_ids = set()
    catalog_paths = set()
    catalog_file = repo_dir / "components.toml"
    if catalog_file.is_file():
        try:
            catalog = tomllib.loads(catalog_file.read_text(encoding="utf-8"))
        except tomllib.TOMLDecodeError as error:
            raise Failure(f"invalid components.toml: {error}") from None
        for component in catalog.get("component", []):
            catalog_ids.add(component.get("id"))
            catalog_paths.add(component.get("path"))
            if not (repo_dir / component["path"]).is_dir() and component["path"]:
                raise Failure(f"catalog path missing from public tree: {component['path']}")
            if component.get("state") == "active":
                entry = repo_dir / component["path"] / component["entry"]
                if not entry.is_file():
                    raise Failure(
                        f"active component entry missing: {component['path']}/{component['entry']}")
    for component in components:
        for field in ("id", "repository", "source_sha", "path",
                      "source_tree_digest", "projected_tree_digest", "transform_digest"):
            if field not in component:
                raise Failure(f"component record missing {field}: {component}")
        identifier = component["id"]
        if identifier in seen_ids:
            raise Failure(f"duplicate component id in SOURCE_MAP: {identifier}")
        seen_ids.add(identifier)
        path = component["path"]
        if path:
            if path in seen_paths:
                raise Failure(f"duplicate component path in SOURCE_MAP: {path}")
            seen_paths.add(path)
            if not (repo_dir / path).is_dir():
                raise Failure(f"component directory missing: {path}")
        for digest_field in ("source_tree_digest", "projected_tree_digest", "transform_digest"):
            value = component[digest_field]
            if not isinstance(value, str) or not value.startswith("sha256:"):
                raise Failure(f"{identifier}: {digest_field} must be sha256")
    if catalog_ids and catalog_ids != seen_ids:
        raise Failure(
            f"catalog ids and SOURCE_MAP components differ: "
            f"catalog-only={sorted(catalog_ids - seen_ids)} map-only={sorted(seen_ids - catalog_ids)}")
    generated = {item.get("path") for item in source_map.get("generated", [])
                 if isinstance(item, dict)}
    if ".github/workflows" not in " ".join(str(path) for path in entries):
        raise Failure("public tree has no governed workflow directory")
    return {
        "repository": source_map.get("public_repository"),
        "components": len(components),
        "files": len(entries),
        "gitlinks": 0,
        "projected_tree_digest": actual,
        "source": source_map.get("source", {}),
        "generated": sorted(generated),
    }


def main(argv: list[str]) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--repo-dir", required=True)
    parser.add_argument("--source-map", default="SOURCE_MAP.json")
    args = parser.parse_args(argv)
    repo_dir = Path(args.repo_dir).resolve()
    source_map = Path(args.source_map)
    if not source_map.is_absolute():
        source_map = repo_dir / source_map
    try:
        summary = verify(repo_dir, source_map)
    except Failure as error:
        print(f"verify-source-map: FAIL: {error}", file=sys.stderr)
        return 1
    print(f"verify-source-map: PASS {json.dumps(summary, ensure_ascii=False, sort_keys=True)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
