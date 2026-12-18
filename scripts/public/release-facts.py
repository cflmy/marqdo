#!/usr/bin/env python3
"""Build deterministic release facts from the public GitHub channel.

The legacy `reconcile-releases.py` required a Gitea/Woodpecker evidence index.
The public release channel is GitHub Actions; this tool derives the same
facts from the published release: tag -> source commit, release workflow run,
and each asset's size/SHA-256 (GitHub's `digest` field). It emits the
`marqdo.release-reconcile.v1` shape consumed by `project-release.py`, with a
deterministic evidence digest over those facts.

Read-only: it never tags, publishes, mirrors or edits a release.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import re
import sys
import urllib.error
import urllib.parse
import urllib.request
import base64

from release_evidence import EVIDENCE_NAME, asset_target, evidence_bytes

GITHUB_API = "https://api.github.com"
SHA = re.compile(r"[0-9a-f]{40}")
DIGEST = re.compile(r"sha256:[0-9a-f]{64}")

# public repository/tag prefix -> root component id
COMPONENTS = {
    "marqdo-cli": {"v": "cli"},
    "marqdo-tool": {"knowledge-v": "knowledge", "view-v": "view", "lint-v": "lint", "prove-v": "prove"},
    "marqdo-std": {
        "stdlib-v": "std",
        "std-collections-v": "std-collections",
        "std-core-v": "std-core",
        "std-data-v": "std-data",
        "std-encoding-v": "std-encoding",
        "std-fs-v": "std-fs",
        "std-io-v": "std-io",
        "std-net-v": "std-net",
        "std-system-v": "std-system",
        "std-text-v": "std-text",
    },
    "marqdo-ext": {
        "ai-v": "ai",
        "archive-v": "archive",
        "browser-v": "browser",
        "cache-v": "cache",
        "crypto-v": "crypto",
        "database-v": "database",
        "datetime-v": "datetime",
        "document-v": "document",
        "engineering-v": "engineering",
        "foreign-v": "foreign",
        "http-v": "http",
        "linalg-v": "linalg",
        "math-v": "math",
        "mcp-v": "mcp",
        "quantum-v": "quantum",
        "regex-v": "regex",
        "security-v": "security",
        "storage-v": "storage",
        "web-design-v": "web-design",
        "web-preview-v": "web-preview",
        "websocket-v": "websocket",
    },
}


def fail(message: str) -> "NoReturn":
    print(f"release-facts: FAIL: {message}", file=sys.stderr)
    raise SystemExit(1)


def request(path: str):
    headers = {"User-Agent": "marqdo-release-facts/1",
               "Accept": "application/vnd.github+json"}
    token = os.environ.get("MARQDO_GITHUB_TOKEN")
    if token:
        headers["Authorization"] = f"Bearer {token}"
    req = urllib.request.Request(GITHUB_API + path, headers=headers)
    try:
        with urllib.request.urlopen(req, timeout=120) as response:
            return json.loads(response.read().decode() or "{}")
    except urllib.error.HTTPError as error:
        fail(f"HTTP {error.code} for {path}")


def release_commit(repo: str, tag: str, target_commitish: str | None = None) -> str:
    if isinstance(target_commitish, str) and SHA.fullmatch(target_commitish):
        return target_commitish
    ref = request(f"/repos/{os.environ.get('MARQDO_PUBLIC_OWNER', 'cflmy')}/{repo}/git/ref/tags/{urllib.parse.quote(tag)}")
    obj = ref.get("object") or {}
    if obj.get("type") == "tag":
        peeled = request(f"/repos/{os.environ.get('MARQDO_PUBLIC_OWNER', 'cflmy')}/{repo}/git/tags/{obj.get('sha')}")
        obj = peeled.get("object") or {}
    sha = obj.get("sha")
    if obj.get("type") != "commit" or not isinstance(sha, str) or not SHA.fullmatch(sha):
        fail(f"{repo} {tag}: cannot resolve the tag commit")
    return sha


def workflow_run(repo: str, sha: str) -> dict:
    data = request(f"/repos/{os.environ.get('MARQDO_PUBLIC_OWNER', 'cflmy')}/{repo}/actions/runs"
                   f"?head_sha={sha}&per_page=20")
    runs = data.get("workflow_runs") if isinstance(data, dict) else None
    for run in runs or []:
        if run.get("name") == "release" and run.get("conclusion") == "success":
            return run
    return None


def source_map_sha(repo: str, tag: str, component: str) -> str | None:
    """Map the public release commit to the internal component commit."""
    owner = os.environ.get("MARQDO_PUBLIC_OWNER", "cflmy")
    path = f"/repos/{owner}/{repo}/contents/SOURCE_MAP.json?ref={urllib.parse.quote(tag)}"
    try:
        data = request(path)
    except SystemExit:
        return None
    content = data.get("content") if isinstance(data, dict) else None
    if not isinstance(content, str):
        return None
    try:
        mapping = json.loads(base64.b64decode(content).decode("utf-8"))
    except (ValueError, UnicodeDecodeError):
        return None
    for item in mapping.get("components") or []:
        if item.get("id") == component:
            sha = item.get("source_sha")
            if isinstance(sha, str) and SHA.fullmatch(sha):
                return sha
    return None


def component_for(repo: str, tag: str) -> str | None:
    table = COMPONENTS.get(repo)
    if not table:
        return None
    for prefix, component in sorted(table.items(), key=lambda item: -len(item[0])):
        if tag.startswith(prefix):
            return component
    return None


def asset_rows(release: dict, component: str) -> list[dict]:
    rows = []
    names = set()
    for asset in release.get("assets") or []:
        name = asset.get("name")
        if name == EVIDENCE_NAME:
            # The evidence index cannot include its own digest.
            continue
        digest = asset.get("digest")
        size = asset.get("size")
        if (not isinstance(name, str) or not name or name in names
                or not isinstance(digest, str) or not DIGEST.fullmatch(digest)
                or type(size) is not int or size < 0):
            fail(f"{release.get('tag_name')}: invalid or duplicate asset {name!r}; check its published size and SHA-256")
        names.add(name)
        rows.append({
            "name": name,
            "size": size,
            "sha256": digest.removeprefix("sha256:"),
            "target": asset_target(name, component),
        })
    if not rows:
        fail(f"{release.get('tag_name')}: release has no assets")
    return sorted(rows, key=lambda row: row["name"])


def published_evidence(release: dict, component: str | None = None) -> dict | None:
    names = (EVIDENCE_NAME, "bundle-evidence.json") if component == "std" else (EVIDENCE_NAME,)
    for evidence_name in names:
        matches = [asset for asset in release.get("assets") or [] if asset.get("name") == evidence_name]
        if not matches:
            continue
        asset = matches[0]
        digest = asset.get("digest")
        if (len(matches) != 1 or not isinstance(digest, str) or not DIGEST.fullmatch(digest)
                or asset.get("state") != "uploaded"):
            fail(f"{release.get('tag_name')}: {evidence_name} does not have a unique uploaded SHA-256")
        return asset
    return None


def prepare_evidence(argv: list[str]) -> int:
    parser = argparse.ArgumentParser(description="Prepare a missing release evidence index from an approved public release.")
    parser.add_argument("--repository", required=True)
    parser.add_argument("--tag", required=True)
    parser.add_argument("--source-sha", required=True)
    parser.add_argument("--run-id", required=True, type=int)
    parser.add_argument("--sha256", required=True)
    parser.add_argument("--out", required=True)
    args = parser.parse_args(argv)
    owner, _, repo = args.repository.partition("/")
    component = component_for(repo, args.tag)
    if (owner != os.environ.get("MARQDO_PUBLIC_OWNER", "cflmy") or not component
            or not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9._-]*", args.tag)
            or not SHA.fullmatch(args.source_sha) or args.run_id <= 0
            or not re.fullmatch(r"[0-9a-f]{64}", args.sha256)):
        fail("supply a registered repository and tag, a full source SHA, a release run ID and the approved evidence SHA-256")

    api = f"/repos/{args.repository}"
    release = request(f"{api}/releases/tags/{urllib.parse.quote(args.tag, safe='')}")
    if release.get("tag_name") != args.tag or release.get("draft") is not False:
        fail(f"{args.repository}@{args.tag}: expected an existing public release")
    actual_source = release_commit(repo, args.tag)
    if actual_source != args.source_sha:
        fail(f"{args.tag}: live tag points to {actual_source}; expected {args.source_sha}")

    run_path = f"{api}/actions/runs/{args.run_id}"
    run = request(run_path)
    run_url = f"https://github.com/{args.repository}/actions/runs/{args.run_id}"
    if (run.get("path") != ".github/workflows/release.yml" or run.get("html_url") != run_url
            or run.get("head_sha") != actual_source or run.get("conclusion") != "success"):
        fail(f"{run_url}: expected a successful release workflow on {actual_source}")
    jobs = request(f"{run_path}/jobs?per_page=100").get("jobs", [])
    if not any(job.get("conclusion") == "success" and job.get("name", "").startswith("publish / publish ")
               for job in jobs):
        fail(f"{run_url}: no successful production publish job")

    body = evidence_bytes(args.repository, component, args.tag, actual_source,
                          asset_rows(release, component), run_url)
    digest = hashlib.sha256(body).hexdigest()
    if digest != args.sha256:
        fail(f"{args.tag}: release evidence SHA-256 is {digest}; expected {args.sha256}. "
             "Check the live asset list and publish run before retrying.")
    existing = published_evidence(release)
    if existing and (existing["digest"] != f"sha256:{digest}" or existing.get("size") != len(body)):
        fail(f"{args.tag}: existing {EVIDENCE_NAME} differs; preserve the published bytes")
    with open(args.out, "wb") as handle:
        handle.write(body)
    print("present" if existing else "missing")
    return 0


def main(argv: list[str]) -> int:
    if argv[:1] == ["evidence"]:
        return prepare_evidence(argv[1:])
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--repositories", required=True,
                        help="comma separated public repository names")
    parser.add_argument("--root-sha", required=True)
    parser.add_argument("--out", required=True)
    args = parser.parse_args(argv)
    if not SHA.fullmatch(args.root_sha):
        fail("--root-sha must be a full commit SHA")
    owner = os.environ.get("MARQDO_PUBLIC_OWNER", "cflmy")
    results = []
    for repo in [item.strip() for item in args.repositories.split(",") if item.strip()]:
        releases = request(f"/repos/{owner}/{repo}/releases?per_page=100")
        if not isinstance(releases, list):
            fail(f"{repo}: release listing is not a list")
        for release in releases:
            if release.get("draft"):
                continue
            tag = release.get("tag_name")
            if not isinstance(tag, str):
                continue
            component = component_for(repo, tag)
            if component is None:
                continue
            public_sha = release_commit(repo, tag, release.get("target_commitish"))
            # The public release index must name the build source that the
            # archive's RELEASE_INFO/SOURCE_SHA records, not the internal
            # projection commit. Consumers verify those bytes directly.
            source_sha = public_sha
            run = workflow_run(repo, public_sha)
            if run is None:
                continue
            assets = asset_rows(release, component)
            ci_url = run.get("html_url")
            published = published_evidence(release, component)
            if published:
                index = published["digest"].removeprefix("sha256:")
                evidence_name = published["name"]
            else:
                body = evidence_bytes(f"{owner}/{repo}", component, tag, source_sha, assets, ci_url)
                index = hashlib.sha256(body).hexdigest()
                evidence_name = EVIDENCE_NAME
            version = tag.split("-v", 1)[1] if "-v" in tag else tag.removeprefix("v")
            evidence_url = (f"https://github.com/{owner}/{repo}/releases/download/"
                            f"{urllib.parse.quote(tag)}/{evidence_name}")
            results.append({
                "component": component,
                "repository": f"{owner}/{repo}",
                "tag": tag,
                "version": version,
                "evidence_url": evidence_url,
                "status": "pending",
                "published_at": release.get("published_at"),
                "source_sha": source_sha,
                "index_sha256": index,
                "ci": {"url": ci_url},
                "dependencies": [],
                "assets": assets,
            })
    report = {
        "schema": "marqdo.release-reconcile.v1",
        "schema_version": 1,
        "root_repository": "cflmy/marqdo",
        "root_sha": args.root_sha,
        "apply": False,
        "scan_complete": True,
        "scan_errors": {},
        "results": sorted(results, key=lambda item: (item["repository"], item["tag"])),
        "counts": {"results": len(results)},
    }
    with open(args.out, "w", encoding="utf-8") as handle:
        json.dump(report, handle, ensure_ascii=False, indent=2, sort_keys=True)
        handle.write("\n")
    print(f"release-facts: {len(results)} release(s) verified")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
