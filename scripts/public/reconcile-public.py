#!/usr/bin/env python3
"""Reconcile the public GitHub/Gitee source and release channels (issue #114).

Read-only: it never merges, tags, releases, uploads or widens permissions.  It
reports structural failures (missing repo, divergent refs, missing SOURCE_MAP)
as a non-zero exit and keeps mirror availability as data, so a pending Gitee
mirror never hides an already-published GitHub release.
"""
from __future__ import annotations

import argparse
import http.client
import json
import os
import socket
import subprocess
import sys
import time
import urllib.error
import urllib.parse
import urllib.request

GITHUB_API = "https://api.github.com"
GITEE_API = "https://gitee.com/api/v5"


class ReconcileError(Exception):
    pass


def owner() -> str:
    return os.environ.get("MARQDO_PUBLIC_OWNER", "cflmy")


def request_json(url: str, headers: dict | None = None, allow_missing: bool = False,
                 attempts: int = 4):
    # Large release listings (the root repository has many releases with long
    # notes) can exceed a megabyte; a dropped chunk must be retried, never
    # silently reported as a structural failure.
    if headers is None:
        headers = {"User-Agent": "marqdo-reconcile/1",
                   "Accept": "application/vnd.github+json"}
        # Authenticate API reads: a shared runner's anonymous quota is quickly
        # exhausted and would be reported as six broken repositories.
        token = os.environ.get("MARQDO_GITHUB_TOKEN")
        if token:
            headers["Authorization"] = f"Bearer {token}"
    request = urllib.request.Request(url, headers=headers)
    last_error: Exception | None = None
    for attempt in range(attempts):
        try:
            with urllib.request.urlopen(request, timeout=120) as response:
                return json.loads(response.read().decode() or "{}")
        except urllib.error.HTTPError as error:
            if allow_missing and error.code == 404:
                return None
            if error.code in {429, 500, 502, 503, 504} and attempt + 1 < attempts:
                last_error = error
                time.sleep(2 ** attempt)
                continue
            raise ReconcileError(f"HTTP {error.code} for {url}") from None
        except (urllib.error.URLError, http.client.HTTPException,
                socket.timeout, ConnectionError) as error:
            last_error = error
            if attempt + 1 < attempts:
                time.sleep(2 ** attempt)
                continue
    raise ReconcileError(f"request failed after retries for {url}: {last_error}")


def ls_remote(url: str) -> dict[str, str]:
    last_error = ""
    for attempt in range(4):
        try:
            result = subprocess.run(["git", "ls-remote", "--heads", url],
                                    capture_output=True, text=True, timeout=120)
        except subprocess.TimeoutExpired:
            last_error = "timed out after 120s"
        else:
            if result.returncode == 0:
                refs = {}
                for line in result.stdout.splitlines():
                    sha, ref = line.split("\t", 1)
                    refs[ref] = sha
                return refs
            last_error = result.stderr.strip()
        if attempt < 3:
            time.sleep(2 ** attempt)
    raise ReconcileError(f"ls-remote failed for {url}: {last_error}")


def source_map_present(repo: str, ref: str) -> bool:
    url = (f"{GITHUB_API}/repos/{owner()}/{repo}/contents/SOURCE_MAP.json"
           f"?ref={urllib.parse.quote(ref)}")
    return request_json(url, allow_missing=True) is not None


def github_releases(repo: str) -> list[dict]:
    data = request_json(f"{GITHUB_API}/repos/{owner()}/{repo}/releases?per_page=100")
    return data if isinstance(data, list) else []


def gitee_release(repo: str, tag: str) -> dict | None:
    token = (os.environ.get("MARQDO_GITEE_TOKEN")
             or os.environ.get("GITEE_TOKEN"))
    url = (f"{GITEE_API}/repos/{owner()}/{repo}/releases/tags/"
           f"{urllib.parse.quote(tag)}")
    if token:
        url += f"?access_token={token}"
    return request_json(url, allow_missing=True)


def reconcile_repository(repo: str) -> dict:
    report = {"repository": repo, "errors": [], "warnings": [], "releases": []}
    github_repo = request_json(f"{GITHUB_API}/repos/{owner()}/{repo}",
                               allow_missing=True)
    if github_repo is None:
        report["errors"].append("GitHub repository missing")
        return report
    branch = github_repo.get("default_branch", "main")
    github_refs = ls_remote(f"https://github.com/{owner()}/{repo}.git")
    gitee_refs = ls_remote(f"https://gitee.com/{owner()}/{repo}.git")
    head = github_refs.get(f"refs/heads/{branch}")
    if head is None:
        report["errors"].append(f"GitHub default branch missing: {branch}")
        return report
    mirror_head = gitee_refs.get(f"refs/heads/{branch}")
    report["default_branch"] = branch
    report["github_head"] = head
    report["gitee_head"] = mirror_head
    if mirror_head is None:
        report["warnings"].append("Gitee default branch missing")
    elif mirror_head != head:
        report["errors"].append(
            f"GitHub/Gitee source refs differ: {head} != {mirror_head}")
    if not source_map_present(repo, head):
        report["errors"].append("SOURCE_MAP.json missing at GitHub head")
    for release in github_releases(repo):
        tag = release.get("tag_name")
        if not tag:
            continue
        entry = {"tag": tag, "github": "available", "gitee": "pending",
                 "assets": []}
        try:
            mirrored = gitee_release(repo, tag)
        except ReconcileError as error:
            report["warnings"].append(f"{tag}: {error}")
            mirrored = None
        if mirrored is None:
            entry["gitee"] = "missing"
        else:
            entry["gitee"] = "available"
            gitee_assets = {asset.get("name"): asset
                            for asset in mirrored.get("assets") or []}
            for asset in release.get("assets") or []:
                name = asset.get("name")
                other = gitee_assets.get(name)
                status = "missing"
                if other is not None:
                    status = "available"
                    if other.get("size") is not None and \
                            int(other["size"]) != int(asset.get("size", -1)):
                        status = "conflict"
                entry["assets"].append({"name": name, "status": status,
                                        "size": asset.get("size")})
        report["releases"].append(entry)
    return report


def main(argv: list[str]) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--repos", required=True,
                        help="comma separated public repository names")
    parser.add_argument("--out", required=True)
    args = parser.parse_args(argv)
    repositories = [item.strip() for item in args.repos.split(",") if item.strip()]
    reports = []
    for repo in repositories:
        try:
            reports.append(reconcile_repository(repo))
        except (ReconcileError, OSError, http.client.HTTPException) as error:
            reports.append({"repository": repo, "errors": [str(error)],
                            "warnings": [], "releases": []})
    report = {"schema": "marqdo.public-reconcile", "schema_version": 1,
              "repositories": reports}
    text = json.dumps(report, ensure_ascii=False, indent=2, sort_keys=True) + "\n"
    with open(args.out, "w", encoding="utf-8") as handle:
        handle.write(text)
    failures = sum(1 for item in reports if item["errors"])
    pending = sum(1 for item in reports for release in item["releases"]
                  if release["gitee"] != "available")
    print(f"reconcile-public: repos={len(reports)} structural_failures={failures} "
          f"pending_mirrors={pending}")
    return 1 if failures else 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
