#!/usr/bin/env python3
"""Verify published releases and reconcile their tracking Issues (marqdo#10)."""

from __future__ import annotations

import argparse
import datetime
import hashlib
import http.client
import json
import os
import re
import sys
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

import impact

PROJECT_ROOT = Path(__file__).resolve().parents[1]
FORGE = "https://git.cflmy.cn"
CI = "https://ci.cflmy.cn"
ROOT_REPOSITORY = "cflmy/marqdo"
LABEL = "release-tracking"
RECONCILE_ACCOUNT = "marqdo-reconcile"
INDEX = "release-evidence.json"
PAGE_SIZE = 50
MAX_PAGES = 100
MAX_INDEX_BYTES = 1024 * 1024
MAX_ASSET_BYTES = 2 * 1024 * 1024 * 1024
APP_SCHEMA = "marqdo.mqdh.release-evidence"
APP_MANIFEST = "mqdh-release.json"
APP_PLATFORM_SCHEMA = "marqdo.mqdh.platform-evidence"
MAX_ASSETS = 128
MAX_DEPENDENCIES = 256
SHA = re.compile(r"[0-9a-f]{40}")
DIGEST = re.compile(r"[0-9a-f]{64}")
BASENAME = re.compile(r"[A-Za-z0-9][A-Za-z0-9._+-]{0,254}")
TAG = re.compile(r"[A-Za-z0-9][A-Za-z0-9._+-]{0,127}")
REPOSITORY = re.compile(r"https://git\.cflmy\.cn/(cflmy/[A-Za-z0-9-]+)\.git")
HISTORICAL_CLI = ("cflmy/marqdo-cli", "v3.0.0-rc.5",
                  "c44b0f943875d563bb7c170f8ccd3fd56a82360f")


class ReconcileError(Exception):
    pass


class ApiUnavailable(ReconcileError):
    """The API could not supply the facts needed to complete the scan."""


def http_error(method, path, status):
    error = ApiUnavailable if status in {401, 403, 429} or status >= 500 else ReconcileError
    return error(f"{method} {path}: HTTP {status}")


class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, request, fp, code, message, headers, newurl):
        return None


class Gitea:
    def __init__(self, token: str, dispatch_token: str = ""):
        self.token = token
        self.dispatch_token = dispatch_token
        self.opener = urllib.request.build_opener(NoRedirect())

    def open(self, method, url, data=None, authorization=None):
        headers = {}
        if authorization:
            headers["Authorization"] = authorization
        if data is not None:
            headers["Content-Type"] = "application/json"
        request = urllib.request.Request(url, data=data, headers=headers, method=method)
        return self.opener.open(request, timeout=30)

    def request(self, method, base, path, data=None, authorization=None):
        try:
            with self.open(method, base + path, data, authorization) as response:
                payload = response.read(8 * MAX_INDEX_BYTES + 1)
                require(len(payload) <= 8 * MAX_INDEX_BYTES, "API response exceeds size limit")
                return json.loads(payload)
        except urllib.error.HTTPError as error:
            raise http_error(method, path, error.code) from error
        except (OSError, ValueError, http.client.HTTPException) as error:
            raise ApiUnavailable(f"{method} {path}: {error}") from error

    def get(self, path):
        return self.request("GET", FORGE + "/api/v1", path,
                            authorization=f"token {self.token}" if self.token else None)

    def post(self, path, data):
        return self.request("POST", FORGE + "/api/v1", path,
                            json.dumps(data).encode(), f"token {self.token}")

    def ci(self, path):
        return self.request("GET", CI + "/api", path)

    def dispatch_ci(self, path, data=None):
        return self.request("GET" if data is None else "POST", CI + "/api", path,
                            None if data is None else json.dumps(data).encode(),
                            f"Bearer {self.dispatch_token}")

    def asset(self, path, size, *, index=False):
        limit = MAX_INDEX_BYTES if index else MAX_ASSET_BYTES
        require(type(size) is int and 0 < size <= limit, "invalid asset size")
        digest = hashlib.sha256()
        payload = bytearray()
        received = 0
        try:
            with self.open("GET", FORGE + path) as response:
                while chunk := response.read(min(1024 * 1024, size - received + 1)):
                    received += len(chunk)
                    require(received <= size, f"asset {path} size mismatch")
                    digest.update(chunk)
                    if index:
                        payload.extend(chunk)
        except urllib.error.HTTPError as error:
            raise http_error("GET", path, error.code) from error
        except (OSError, http.client.HTTPException) as error:
            raise ApiUnavailable(f"GET {path}: {error}") from error
        require(received == size, f"asset {path} size mismatch")
        return digest.hexdigest(), bytes(payload)


def require(condition, message):
    if not condition:
        raise ReconcileError(message)


def match(pattern, value):
    return isinstance(value, str) and pattern.fullmatch(value) is not None


def exact_fields(value, fields, optional=()):
    return (isinstance(value, dict) and set(fields) <= value.keys()
            and value.keys() <= set(fields) | set(optional))


def unique_object(pairs):
    result = dict(pairs)
    require(len(result) == len(pairs), "release evidence contains duplicate JSON fields")
    return result


def pages(client, path, **params):
    for page in range(1, MAX_PAGES + 1):
        query = urllib.parse.urlencode(dict(params, limit=PAGE_SIZE, page=page))
        batch = client.get(f"{path}?{query}")
        require(isinstance(batch, list) and all(isinstance(item, dict) for item in batch),
                f"{path}: invalid page {page}")
        require(len(batch) <= PAGE_SIZE, f"{path}: invalid page size")
        yield from batch
        if len(batch) < PAGE_SIZE:
            return
    raise ReconcileError(f"{path}: pagination limit reached")


def timestamp(value):
    try:
        result = datetime.datetime.fromisoformat(value)
    except (TypeError, ValueError) as error:
        raise ReconcileError("invalid release timestamp") from error
    require(result.tzinfo is not None, "release timestamp requires a time zone")
    return result.astimezone(datetime.timezone.utc)


def managed_repositories(root):
    try:
        revision = impact.resolve(root, "HEAD")
        graph, unverified = impact.load_graph(root, revision, "root")
    except impact.ImpactError as error:
        raise ReconcileError(str(error)) from error
    require(not unverified, "; ".join(unverified))
    managed = {}
    for cid, item in sorted(graph.items()):
        if not item["sha"]:
            continue
        remote = item["remote"] or ""
        canonical = REPOSITORY.fullmatch(remote)
        require(canonical is not None, f"{cid}: non-canonical repository")
        repository = canonical[1]
        require(repository not in managed, f"duplicate repository {repository}")
        path = item["path"]
        if item["parent"]:
            path = f"{graph[item['parent']]['path']}/{path}"
        managed[repository] = {**item, "path": path, "repository": repository}
    return revision, graph, managed


def ci_repository(client, repository):
    repo = client.ci(f"/repos/lookup/{repository}")
    forge_repo = client.get(f"/repos/{repository}")
    require(isinstance(repo, dict) and repo.get("full_name") == repository
            and type(repo.get("id")) is int and repo["id"] > 0
            and isinstance(forge_repo, dict) and type(forge_repo.get("id")) is int
            and repo.get("forge_remote_id") == str(forge_repo["id"]),
            "CI repository identity mismatch")
    return repo["id"], forge_repo


def verify_pipeline(client, repository, source_sha, evidence):
    require(exact_fields(evidence, {"pipeline_number", "url", "source_sha"}),
            "invalid component CI evidence")
    number = evidence["pipeline_number"]
    require(type(number) is int and number > 0 and evidence["source_sha"] == source_sha,
            "release has no component CI evidence for its exact SHA")
    repo_id, _ = ci_repository(client, repository)
    expected_url = f"{CI}/repos/{repo_id}/pipeline/{number}"
    require(evidence["url"] == expected_url, "component CI URL mismatch")
    pipeline = client.ci(f"/repos/{repo_id}/pipelines/{number}")
    workflow = "main" if repository == "cflmy/marqdo-cli" else "ci"
    require(isinstance(pipeline, dict) and pipeline.get("number") == number
            and pipeline.get("commit") == source_sha and pipeline.get("status") == "success"
            and pipeline.get("event") in {"push", "pull_request", "manual"}
            and any(w.get("name") == workflow and w.get("state") == "success"
                    and any(step.get("type") == "commands" and step.get("state") == "success"
                            for step in w.get("children", []))
                    for w in pipeline.get("workflows", [])), "component CI did not verify the exact SHA")


def github_ci(evidence, source_sha):
    """Verify the GitHub Actions run recorded in the app release evidence.

    Gitea stays the source/release authority; GitHub is the CI/CD executor. The
    run is accepted only when it executed on the exact authoritative source
    commit (`head_sha == source_sha`, which the byte-identical `ci-source` mirror
    guarantees), completed successfully, and names that SHA in its run name.
    """
    ci = evidence.get("ci")
    require(isinstance(ci, dict), "app release evidence has no CI identity")
    require(ci.get("provider") == "github-actions", "unsupported app CI provider")
    workflow = ci.get("workflow")
    run_id = ci.get("run_id")
    run_url = ci.get("run_url")
    head_sha = ci.get("head_sha")
    require(isinstance(workflow, str) and 0 < len(workflow) <= 128, "invalid GitHub workflow name")
    require(type(run_id) is int and run_id > 0, "invalid GitHub run id")
    require(head_sha == source_sha, "GitHub CI source SHA mismatch")
    repository = (os.environ.get("MQDH_GITHUB_REPOSITORY")
                  or "cflmy/marqdo-app-harness").strip()
    canonical = f"https://github.com/{repository}/actions/runs/{run_id}"
    require(run_url == canonical, "GitHub run URL is not canonical")
    api = (os.environ.get("GITHUB_API") or "https://api.github.com").rstrip("/")
    headers = {"Accept": "application/vnd.github+json", "User-Agent": "marqdo-reconcile"}
    token = (os.environ.get("GITHUB_TOKEN") or os.environ.get("MQDH_GITHUB_TOKEN") or "").strip()
    if token != "":
        headers["Authorization"] = f"token {token}"
    request = urllib.request.Request(f"{api}/repos/{repository}/actions/runs/{run_id}", headers=headers)
    try:
        with urllib.request.urlopen(request, timeout=60) as response:
            run = json.loads(response.read().decode("utf-8"), object_pairs_hook=unique_object)
    except urllib.error.HTTPError as error:
        raise ReconcileError(f"cannot verify GitHub Actions run {run_id}: HTTP {error.code}") from error
    except (OSError, ValueError) as error:
        raise ReconcileError(f"cannot verify GitHub Actions run {run_id}: {error}") from error
    require(isinstance(run, dict), "invalid GitHub Actions run response")
    require(run.get("status") == "completed" and run.get("conclusion") == "success",
            "GitHub Actions run did not succeed")
    require(run.get("path") == f".github/workflows/{workflow}",
            "GitHub Actions run workflow mismatch")
    require(run.get("head_sha") == source_sha,
            "GitHub Actions run did not execute on the authoritative source SHA")
    title = run.get("display_title")
    require(isinstance(title, str) and source_sha in title,
            "GitHub Actions run does not name the authoritative source SHA")
    return {"pipeline_number": run_id, "url": canonical, "source_sha": source_sha,
            "provider": "github-actions", "workflow": workflow}


def app_ci(client, repository, source_sha, evidence=None):
    """Find the successful same-SHA CI evidence that produced the app."""
    if isinstance(evidence, dict) and isinstance(evidence.get("ci"), dict) \
            and evidence["ci"].get("provider") == "github-actions":
        return github_ci(evidence, source_sha)
    repo_id, _ = ci_repository(client, repository)
    pipelines = client.ci(f"/repos/{repo_id}/pipelines?per_page=50")
    require(isinstance(pipelines, list) and pipelines, "cannot list app CI pipelines")
    workflow = "main" if repository == "cflmy/marqdo-cli" else "ci"
    for pipeline in pipelines:
        if not isinstance(pipeline, dict):
            continue
        number = pipeline.get("number")
        if (pipeline.get("commit") != source_sha or pipeline.get("status") != "success"
                or pipeline.get("event") not in {"push", "pull_request", "manual", "tag"}
                or type(number) is not int or number <= 0):
            continue
        detail = client.ci(f"/repos/{repo_id}/pipelines/{number}")
        require(isinstance(detail, dict) and detail.get("commit") == source_sha
                and detail.get("status") == "success", "app CI identity mismatch")
        if any(w.get("name") == workflow and w.get("state") == "success"
               and any(step.get("type") == "commands" and step.get("state") == "success"
                       for step in w.get("children", []))
               for w in detail.get("workflows", [])):
            return {"pipeline_number": number,
                    "url": f"{CI}/repos/{repo_id}/pipeline/{number}",
                    "source_sha": source_sha}
    raise ReconcileError("app release has no successful same-SHA component CI")


def verify_app_release(client, repository, component, tag, source_sha, assets, graph):
    """Verify one application release against its own evidence/manifest contract."""
    require(APP_MANIFEST in assets, "app release manifest missing")
    require(INDEX in assets, "release evidence index missing")
    index_digest, payload = client.asset(*assets.pop(INDEX), index=True)
    try:
        evidence = json.loads(payload, object_pairs_hook=unique_object)
    except (UnicodeDecodeError, ValueError, RecursionError) as error:
        raise ReconcileError("invalid app release evidence JSON") from error
    require(isinstance(evidence, dict) and evidence.get("schema") == APP_SCHEMA
            and evidence.get("schema_version") == 1, "invalid app release evidence schema")
    require(evidence.get("status") == "PASS" and evidence.get("tag") == tag,
            "app release evidence identity mismatch")
    version = evidence.get("version")
    require(isinstance(version, str) and match(BASENAME, version), "invalid app release version")
    app = evidence.get("app")
    require(isinstance(app, dict) and app.get("source_sha") == source_sha,
            "app release source SHA mismatch")
    platform = evidence.get("platform")
    if isinstance(platform, dict):
        target = platform.get("target")
    else:
        target = evidence.get("target")
    require(isinstance(target, str) and match(BASENAME, target), "invalid app platform")
    archive = evidence.get("archive")
    require(isinstance(archive, dict) and isinstance(archive.get("name"), str)
            and archive["name"] in assets and archive["name"].endswith(".tar.gz"),
            "app release archive asset missing")
    archive_name = archive["name"]
    sidecar_name = archive_name + ".sha256"
    require(sidecar_name in assets, "app release checksum asset missing")
    archive_size = assets[archive_name][1]
    require(archive_size == archive.get("size"), "app archive size mismatch")
    archive_digest, _ = client.asset(*assets.pop(archive_name))
    require(archive_digest == archive.get("sha256"), "app archive digest mismatch")
    sidecar_size = assets[sidecar_name][1]
    sidecar_digest, sidecar_bytes = client.asset(*assets.pop(sidecar_name), index=True)
    require(sidecar_bytes.decode("ascii", "strict").split()[0] == archive_digest,
            "app archive checksum asset mismatch")
    manifest_size = assets[APP_MANIFEST][1]
    manifest_digest, manifest_bytes = client.asset(*assets.pop(APP_MANIFEST), index=True)
    try:
        manifest = json.loads(manifest_bytes, object_pairs_hook=unique_object)
    except (UnicodeDecodeError, ValueError, RecursionError) as error:
        raise ReconcileError("invalid app release manifest JSON") from error
    require(isinstance(manifest, dict), "invalid app release manifest")
    manifest_app = manifest.get("app") if isinstance(manifest.get("app"), dict) else {}
    manifest_asset = manifest.get("asset") if isinstance(manifest.get("asset"), dict) else {}
    require(manifest_app.get("version") == version and manifest_app.get("source_sha") == source_sha
            and manifest_asset.get("name") == archive_name
            and manifest_asset.get("size") == archive_size
            and manifest_asset.get("sha256") == archive_digest,
            "app release manifest does not match the published bytes")
    # Native lanes publish per-platform evidence/installer fragments that name
    # the platform target of the assets they describe. The root report must
    # expose that target so a per-platform acceptance record can select the
    # installer it accepted without inventing a second release protocol.
    declared_platform_assets = {}
    for name in sorted(assets):
        if not name.endswith(".json"):
            continue
        path, size = assets[name]
        digest, payload = client.asset(path, size, index=True)
        try:
            document = json.loads(payload, object_pairs_hook=unique_object)
        except (UnicodeDecodeError, ValueError, RecursionError):
            continue
        if not isinstance(document, dict):
            continue
        declared_target = None
        declared = []
        if document.get("schema") == APP_PLATFORM_SCHEMA:
            declared_target = (document.get("platform") or {}).get("target")
            declared = document.get("assets") if isinstance(document.get("assets"), list) else []
        elif name.startswith("mqdh-installer-") and isinstance(document.get("name"), str):
            declared_target = document.get("target")
            declared = [document]
        if not isinstance(declared_target, str) or not match(BASENAME, declared_target):
            continue
        declared_platform_assets[name] = (size, digest, declared_target)
        for item in declared:
            if isinstance(item, dict) and isinstance(item.get("name"), str):
                declared_platform_assets[item["name"]] = (
                    item.get("size"), item.get("sha256"), declared_target)
    records = [
        {"name": archive_name, "size": archive_size, "target": target, "sha256": archive_digest},
        {"name": sidecar_name, "size": sidecar_size, "target": target, "sha256": sidecar_digest},
        {"name": APP_MANIFEST, "size": manifest_size, "target": target, "sha256": manifest_digest},
    ]
    for name, (path, size) in sorted(assets.items()):
        digest, _ = client.asset(path, size)
        declared = declared_platform_assets.get(name)
        record_target = target
        if declared is not None:
            declared_size, declared_digest, record_target = declared
            require(declared_size == size and declared_digest == digest,
                    f"per-platform evidence does not describe asset {name}")
        records.append({"name": name, "size": size, "target": record_target, "sha256": digest})
    require(set(declared_platform_assets) <= {record["name"] for record in records},
            "per-platform evidence names an unpublished asset")
    require(len({record["name"] for record in records}) == len(records),
            "duplicate app release asset")
    dependencies = evidence.get("dependencies", [])
    require(isinstance(dependencies, list) and len(dependencies) <= MAX_DEPENDENCIES,
            "invalid app release dependency list")
    seen = set()
    for dependency in dependencies:
        require(exact_fields(dependency, {"id", "source_sha"})
                and isinstance(dependency["id"], str) and dependency["id"] in graph
                and dependency["id"] not in seen and dependency["id"] != component["id"]
                and match(SHA, dependency["source_sha"]), "invalid app release dependency identity")
        seen.add(dependency["id"])
    require(set(component["requires"]) <= seen, "app release evidence is missing a declared dependency")
    return {"source_sha": source_sha, "index_sha256": index_digest,
            "ci": app_ci(client, repository, source_sha, evidence),
            "assets": sorted(records, key=lambda record: record["name"]),
            "dependencies": dependencies}


def asset_path(repository, tag, asset):
    name = asset.get("name")
    require(match(BASENAME, name), "unsafe release asset name")
    escaped = urllib.parse.quote(name, safe="")
    path = f"/{repository}/releases/download/{urllib.parse.quote(tag, safe='')}/{escaped}"
    require(asset.get("browser_download_url") == FORGE + path,
            f"asset {name} has a non-canonical URL")
    return path


def verify_release(client, repository, component, tag, release, graph):
    identity = client.get(f"/repos/{repository}/tags/{urllib.parse.quote(tag, safe='')}")
    require(isinstance(identity, dict) and identity.get("name") == tag
            and isinstance(identity.get("commit"), dict)
            and match(SHA, identity["commit"].get("sha")), "invalid release tag identity")
    source_sha = identity["commit"]["sha"]
    attachments = release.get("assets")
    require(isinstance(attachments, list) and 0 < len(attachments) <= MAX_ASSETS + 1,
            "missing or excessive release assets")
    assets = {}
    for asset in attachments:
        require(isinstance(asset, dict), "invalid release asset")
        path = asset_path(repository, tag, asset)
        name = asset["name"]
        require(name not in assets, "duplicate release asset")
        assets[name] = (path, asset.get("size"))
    if INDEX not in assets and (repository, tag, source_sha) == HISTORICAL_CLI:
        return {"source_sha": source_sha, "historical": True}
    if component.get("kind") == "app":
        return verify_app_release(client, repository, component, tag, source_sha, assets, graph)

    require(INDEX in assets, "release evidence index missing")
    index_digest, payload = client.asset(*assets.pop(INDEX), index=True)
    try:
        evidence = json.loads(payload, object_pairs_hook=unique_object)
    except (UnicodeDecodeError, ValueError, RecursionError) as error:
        raise ReconcileError("invalid release evidence JSON") from error
    require(exact_fields(evidence, {"repository", "component_id", "tag", "source_sha",
                                    "ci", "assets", "dependencies"}), "invalid release evidence fields")
    require((evidence["repository"], evidence["component_id"], evidence["tag"], evidence["source_sha"])
            == (repository, component["id"], tag, source_sha), "release evidence identity mismatch")
    verify_pipeline(client, repository, source_sha, evidence["ci"])

    dependencies = evidence["dependencies"]
    require(isinstance(dependencies, list) and len(dependencies) <= MAX_DEPENDENCIES,
            "invalid release dependency list")
    seen = set()
    for dependency in dependencies:
        require(exact_fields(dependency, {"id", "source_sha"}, {"asset_sha256"})
                and isinstance(dependency["id"], str) and dependency["id"] in graph
                and dependency["id"] not in seen and dependency["id"] != component["id"]
                and match(SHA, dependency["source_sha"])
                and ("asset_sha256" not in dependency or match(DIGEST, dependency["asset_sha256"])),
                "invalid release dependency identity")
        seen.add(dependency["id"])
    require(set(component["requires"]) <= seen, "release evidence is missing a declared dependency")

    records = evidence["assets"]
    require(isinstance(records, list) and 0 < len(records) == len(assets),
            "release evidence does not cover the published assets")
    for item in records:
        require(exact_fields(item, {"name", "size", "target", "sha256"})
                and match(BASENAME, item["name"]) and item["name"] in assets
                and match(BASENAME, item["target"]) and match(DIGEST, item["sha256"])
                and type(item["size"]) is int, "invalid release asset evidence")
        path, size = assets.pop(item["name"])
        require(size == item["size"], f"asset {item['name']} size mismatch")
        digest, _ = client.asset(path, size)
        require(digest == item["sha256"], f"asset {item['name']} digest mismatch")
    return {"source_sha": source_sha, "index_sha256": index_digest,
            "ci": evidence["ci"], "assets": records, "dependencies": dependencies}


def release_marker(repository, tag):
    return f"<!-- marqdo:release-reconcile repository={repository} tag={tag} -->"


def identity_marker(entry):
    return f"<!-- marqdo:verified-release {entry['source_sha']} {entry['index_sha256']} -->"


def consumer_inputs(entry, graph):
    release_key = hashlib.sha256(
        f"{entry['repository']}\n{entry['tag']}\n{entry['source_sha']}".encode()
    ).hexdigest()
    release = {key: entry[key] for key in ("repository", "tag", "source_sha", "index_sha256")}
    release["assets"] = sorted(entry["assets"], key=lambda asset: asset["name"])
    release["dependencies"] = sorted(entry["dependencies"], key=lambda dependency: dependency["id"])
    conflicts = [dependency["id"] for dependency in release["dependencies"]
                 if dependency["source_sha"] != graph[dependency["id"]]["sha"]]
    tasks = []
    for consumer_id in entry["direct_consumers"]:
        consumer = graph[consumer_id]
        remote = REPOSITORY.fullmatch(consumer.get("remote") or "")
        require(remote is not None and match(SHA, consumer.get("sha")),
                f"{consumer_id}: consumer is missing its managed repository or accepted SHA")
        inputs = {
            "release": release,
            "consumer": {"id": consumer_id, "source_sha": consumer["sha"]},
            "accepted_dependencies": [
                {"id": dep, "source_sha": graph[dep]["sha"]} for dep in sorted(consumer["requires"])
                if dep != entry["component"]
            ],
        }
        digest = hashlib.sha256(json.dumps(inputs, sort_keys=True, separators=(",", ":")).encode()).hexdigest()
        key = hashlib.sha256(f"{release_key}\n{consumer_id}\n{digest}".encode()).hexdigest()
        tasks.append({"consumer": consumer_id, "repository": remote[1], "key": key, "digest": digest,
                      "baseline_sha": consumer["sha"], "inputs": inputs,
                      "status": "waiting-for-dependencies" if conflicts else "pending",
                      "different_dependencies": conflicts})
    return release_key, tasks


def tracking_body(entry):
    lines = [entry["marker"], f"## {entry['repository']} {entry['tag']}",
             "", f"- Component: {entry['component']} ({entry['path']})",
             f"- Published: {entry['published_at']}", f"- Accepted gitlink: {entry['accepted_sha']}",
             f"- Release: {FORGE}/{entry['repository']}/releases/tag/{entry['tag']}"]
    if "error" in entry:
        return "\n".join(lines + ["", "## Blocked", "", f"- {entry['error']}"])
    return "\n".join(lines + ["", identity_marker(entry),
        f"- Source SHA: {entry['source_sha']}", f"- Index SHA-256: {entry['index_sha256']}",
        f"- Component CI: {entry['ci']['url']}",
        "", "## Verified assets", "",
        *(f"- {a['name']} ({a['target']}, {a['size']} bytes): {a['sha256']}" for a in entry["assets"]),
        "", "## Pending consumer validation", "",
        f"- Direct consumers: {', '.join(entry['direct_consumers']) or 'none'}",
        *(f"- {task['consumer']} at {task['baseline_sha']}: {task['status']} (inputs {task['digest']})"
          for task in entry["consumer_tasks"]),
        f"- Affected: {', '.join(entry['affected']) or 'none'}",
        f"- Governance owner: {entry['governance_owner']}"])


def is_writer(record):
    return (record.get("user") or {}).get("login") == RECONCILE_ACCOUNT


def tracking_comments(client, issues_url, tracker):
    if not is_writer(tracker):
        return []
    comments_url = f"{issues_url}/{tracker['number']}/comments"
    return [comment.get("body") or "" for comment in pages(client, comments_url)
            if is_writer(comment)]


def ensure_tracking_note(client, issues_url, tracker, entry, comments):
    if not is_writer(tracker):
        entry["tracking_update"] = "tracker author differs from configured account"
        return
    note = tracking_body(entry)
    if note not in comments and note != tracker.get("body"):
        client.post(f"{issues_url}/{tracker['number']}/comments", {"body": note})


def verify_apply_context(client, root_sha):
    writer = client.get("/user")
    require(isinstance(writer, dict) and writer.get("login") == RECONCILE_ACCOUNT
            and writer.get("is_admin") is False, "apply requires the non-admin reconcile account")
    root = client.get(f"/repos/{ROOT_REPOSITORY}")
    require(isinstance(root, dict) and root.get("default_branch") == "main",
            "apply requires the root default branch")
    verify_root_base(client, root_sha)


def verify_root_base(client, root_sha):
    branch = client.get(f"/repos/{ROOT_REPOSITORY}/branches/main")
    require(isinstance(branch, dict) and branch.get("protected") is True
            and (branch.get("commit") or {}).get("id") == root_sha,
            "apply requires the current protected root commit")


def register_consumer_tasks(client, root_sha, entry, issue_cache):
    for task in entry["consumer_tasks"]:
        issues_url = f"/repos/{task['repository']}/issues"
        marker = f"<!-- marqdo:upstream release={entry['release_key']} consumer={task['consumer']} -->"
        body = "\n".join([
            marker,
            f"<!-- marqdo:candidate-inputs {task['key']} -->",
            "",
            f"- Root tracking issue: {FORGE}/{ROOT_REPOSITORY}/issues/{entry['issue']}",
            f"- Root candidate: {root_sha}",
            f"- Consumer baseline: {task['baseline_sha']}",
            f"- Input digest: {task['digest']}",
            f"- State: {task['status']}",
            "",
            "```json",
            json.dumps(task["inputs"], ensure_ascii=False, sort_keys=True, indent=2),
            "```",
        ])
        try:
            if issues_url not in issue_cache:
                issue_cache[issues_url] = list(pages(client, issues_url, state="all", type="issues"))
            issues = issue_cache[issues_url]
            matches = [issue for issue in issues if is_writer(issue)
                       and (issue.get("body") or "").splitlines()[:1] == [marker]]
            require(len(matches) <= 1, "multiple matching consumer tasks")
            if matches:
                issue = matches[0]
                if issue["state"] == "open":
                    comments = tracking_comments(client, issues_url, issue)
                    key_line = f"<!-- marqdo:candidate-inputs {task['key']} -->"
                    baselines = [note.splitlines() for note in [issue["body"], *comments]
                                 if note.splitlines()[:1] == [marker]]
                    if not {key_line, f"- Root candidate: {root_sha}"} <= set(baselines[-1]):
                        verify_root_base(client, root_sha)
                        client.post(f"{issues_url}/{issue['number']}/comments", {"body": body})
                else:
                    task["registration"] = "closed"
            else:
                verify_root_base(client, root_sha)
                issue = client.post(issues_url, {
                    "title": f"[upstream] {entry['component']} {entry['tag']} for {task['consumer']}",
                    "body": body,
                })
                issues.append(issue)
            task["issue"] = issue["number"]
            task.setdefault("registration", "recorded")
        except ReconcileError as error:
            task.update(registration="blocked", error=str(error))


def verify_dispatch_identity(client):
    actor = client.dispatch_ci("/user")
    require(isinstance(actor, dict) and actor.get("login") == RECONCILE_ACCOUNT
            and not actor.get("admin") and not actor.get("admin_env"),
            "dispatch requires the non-admin reconcile account in Woodpecker")


def dispatch_consumer(client, root_sha, task, published_at, can_start):
    repo_id, forge_repo = ci_repository(client, task["repository"])
    branch = forge_repo.get("default_branch")
    require(match(BASENAME, branch), "consumer has an unsupported default branch name")
    protected = client.get(f"/repos/{task['repository']}/branches/{branch}")
    require(protected.get("protected") is True
            and (protected.get("commit") or {}).get("id") == task["baseline_sha"],
            "consumer default branch is unprotected or differs from the accepted gitlink")
    ref = urllib.parse.urlencode({"ref": task["baseline_sha"]})
    try:
        config = client.get(f"/repos/{task['repository']}/contents/.woodpecker/upstream.yml?{ref}")
    except ReconcileError as error:
        if str(error).endswith(": HTTP 404"):
            task["dispatch_status"] = "no-upstream-workflow"
            return False
        raise
    require(config.get("type") == "file", "consumer upstream workflow is not a repository file")

    api = f"/repos/{repo_id}"
    permissions = client.dispatch_ci(f"{api}/permissions")
    require(permissions.get("push") is True and permissions.get("admin") is False,
            "dispatch needs project-level push permission without project admin")
    require(type(task["issue"]) is int and task["issue"] > 0, "invalid consumer issue number")
    key = hashlib.sha256(f"{root_sha}\n{task['key']}".encode()).hexdigest()
    variables = {"MARQDO_UPSTREAM_ISSUE": str(task["issue"]), "MARQDO_UPSTREAM_TASK": key}

    def corresponds(pipeline):
        return (type(pipeline.get("number")) is int and pipeline["number"] > 0
                and pipeline.get("event") == "manual" and pipeline.get("branch") == branch
                and pipeline.get("selected_workflow") == "upstream"
                and pipeline.get("author") == RECONCILE_ACCOUNT
                and pipeline.get("commit") == task["baseline_sha"]
                and pipeline.get("variables") == variables)

    # Check Woodpecker's actual runs, including an accepted POST whose response
    # was lost. A failed run remains evidence until the task inputs change.
    pipelines = f"{api}/pipelines"
    for page in range(1, MAX_PAGES + 1):
        query = urllib.parse.urlencode(dict(event="manual", branch=branch, after=published_at,
                                           page=page, perPage=PAGE_SIZE))
        records = client.dispatch_ci(f"{pipelines}?{query}")
        require(isinstance(records, list) and len(records) <= PAGE_SIZE, "invalid CI pipeline page")
        existing = next((pipeline for pipeline in records if corresponds(pipeline)), None)
        if existing or len(records) < PAGE_SIZE:
            break
    else:
        raise ReconcileError("CI pipeline pagination limit reached")
    started = False
    if existing is None:
        if not can_start:
            task["dispatch_status"] = "queued-for-dispatch"
            return False
        verify_root_base(client, root_sha)
        existing = client.dispatch_ci(pipelines, {"branch": branch, "workflow": "upstream",
                                                  "variables": variables})
        require(isinstance(existing, dict) and corresponds(existing),
                "dispatched pipeline differs from the intended consumer task")
        started = True
    task["dispatch_status"] = existing["status"]
    task["pipeline"] = f"{CI}/repos/{repo_id}/pipeline/{existing['number']}"
    return started


def reconcile(client, root=PROJECT_ROOT, apply=False, report_out=None, cutoff=None, dispatch=False):
    root_sha, graph, managed = managed_repositories(root)
    cutoff_time = timestamp(cutoff) if cutoff else None
    issues_url = f"/repos/{ROOT_REPOSITORY}/issues"
    issues = list(pages(client, issues_url, state="all", type="issues", labels=LABEL))
    if apply:
        verify_apply_context(client, root_sha)
    dispatch_status, dispatch_error, starts = "disabled", None, 0
    if apply and dispatch:
        try:
            verify_dispatch_identity(client)
            dispatch_status = "enabled"
        except ReconcileError as error:
            dispatch_status, dispatch_error = "unavailable", str(error)
    labels = f"/repos/{ROOT_REPOSITORY}/labels"
    label_id = next((x["id"] for x in pages(client, labels) if x.get("name") == LABEL), None) if apply else None
    results, errors, consumer_issues = [], {}, {}
    for repository, component in managed.items():
        known_tags = set()
        try:
            releases = list(pages(client, f"/repos/{repository}/releases"))
            for release in releases:
                if release.get("draft"):
                    continue
                tag = release.get("tag_name")
                require(match(TAG, tag), "invalid release tag in listing")
                require(tag not in known_tags, f"duplicate release in paginated listing: {tag}")
                known_tags.add(tag)
                published = timestamp(release.get("published_at") or release.get("created_at"))
                marker = release_marker(repository, tag)
                trackers = [issue for issue in issues
                            if (issue.get("body") or "").splitlines()[:1] == [marker]]
                if cutoff_time and published < cutoff_time and not trackers:
                    continue
                entry = {
                    "component": component["id"], "path": component["path"], "repository": repository,
                    "tag": tag, "marker": marker, "published_at": published.isoformat(),
                    "accepted_sha": component["sha"],
                    "component_state": component["state"],
                }
                comments = tracking_comments(client, issues_url, trackers[0]) if len(trackers) == 1 else []
                recorded = comments + ([trackers[0].get("body") or ""] if trackers and
                                       is_writer(trackers[0]) else [])
                try:
                    require(len(trackers) <= 1, "multiple release tracking Issues")
                    entry.update(verify_release(client, repository, component, tag, release, graph))
                    if entry.get("historical"):
                        entry["status"] = "historical-baseline"
                    else:
                        affected, domains, co_validation = impact.affected_set(
                            graph, graph, [{"id": component["id"]}])
                        direct = [cid for cid, item in graph.items()
                                  if component["id"] in item["requires"]]
                        entry.update(status="pending", affected=affected, domains=domains,
                                     checks_with=co_validation,
                                     direct_consumers=sorted(cid for cid in direct if graph[cid]["state"] == "active"),
                                     planned_consumers=sorted(cid for cid in direct if graph[cid]["state"] == "planned"),
                                     governance_owner=component["parent"] or ROOT_REPOSITORY)
                        old = {line for body in recorded for line in body.splitlines()
                               if line.startswith("<!-- marqdo:verified-release ")}
                        require(not old or old == {identity_marker(entry)},
                                "published release identity or index digest changed")
                        entry["release_key"], entry["consumer_tasks"] = consumer_inputs(entry, graph)
                except ApiUnavailable:
                    raise
                except ReconcileError as error:
                    entry.update(status="blocked", error=str(error))

                if trackers:
                    entry["issue"] = trackers[0]["number"]
                    if entry["status"] == "pending" and any(
                            identity_marker(entry) in body.splitlines() for body in recorded):
                        entry["status"] = "tracked"
                    if apply and len(trackers) == 1 and entry["status"] in {"pending", "tracked", "blocked"}:
                        ensure_tracking_note(client, issues_url, trackers[0], entry, comments)
                elif apply and entry["status"] in {"pending", "blocked"}:
                    require(label_id is not None, f"tracking label {LABEL!r} is missing")
                    created = client.post(issues_url, {
                        "title": f"[release] {repository} {tag}", "labels": [label_id],
                        "body": tracking_body(entry),
                    })
                    entry["issue"] = created["number"]
                    if entry["status"] == "pending":
                        entry["status"] = "created"
                if (apply and entry.get("consumer_tasks") and not entry.get("tracking_update")
                        and entry["status"] in {"created", "pending", "tracked"}
                        and (not trackers or trackers[0]["state"] == "open")):
                    register_consumer_tasks(client, root_sha, entry, consumer_issues)
                    if dispatch_status == "enabled":
                        for task in entry["consumer_tasks"]:
                            if task["status"] != "pending" or task["registration"] != "recorded":
                                continue
                            try:
                                starts += dispatch_consumer(client, root_sha, task, entry["published_at"],
                                                            can_start=starts < 4)
                            except ReconcileError as error:
                                task.update(dispatch_status="blocked", dispatch_error=str(error))
                results.append(entry)
            prefix = f"<!-- marqdo:release-reconcile repository={repository} tag="
            for issue in issues:
                marker = (issue.get("body") or "").partition("\n")[0]
                if marker.startswith(prefix) and marker.endswith(" -->"):
                    tag = marker[len(prefix):-4]
                    if match(TAG, tag) and tag not in known_tags:
                        error = "previously tracked release is absent from the public list"
                        entry = {"repository": repository, "component": component["id"],
                                 "tag": tag, "issue": issue["number"], "status": "blocked",
                                 "error": error}
                        if apply and is_writer(issue):
                            note = f"{marker}\n\n## Blocked\n\n- {error}"
                            if note not in tracking_comments(client, issues_url, issue):
                                client.post(f"{issues_url}/{issue['number']}/comments", {"body": note})
                        results.append(entry)
        except ReconcileError as error:
            errors[repository] = str(error)
    report = {
        "schema": "marqdo.release-reconcile.v1", "schema_version": 1,
        "root_repository": ROOT_REPOSITORY, "root_sha": root_sha,
        "apply": apply, "repositories": len(managed), "releases": len(results),
        "scan_complete": not errors, "scan_errors": errors, "results": results,
        "dispatch_status": dispatch_status,
        "counts": {status: sum(item["status"] == status for item in results)
                   for status in sorted({item["status"] for item in results})},
        "generated_at": datetime.datetime.now(datetime.timezone.utc).isoformat(),
    }
    if dispatch_error:
        report["dispatch_error"] = dispatch_error
    if report_out:
        report_out.parent.mkdir(parents=True, exist_ok=True)
        report_out.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    return report


def main(argv):
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--plan", action="store_true", help="verify without writing to Gitea (default)")
    mode.add_argument("--apply", action="store_true", help="reconcile release tracking Issues")
    parser.add_argument("--report-out", type=Path)
    parser.add_argument("--root", type=Path, default=PROJECT_ROOT)
    parser.add_argument("--published-after", default=os.environ.get("MARQDO_RECONCILE_PUBLISHED_AFTER"))
    args = parser.parse_args(argv)
    token = os.environ.get("MARQDO_GIT_TOKEN", "")
    dispatch_token = os.environ.get("MARQDO_WOODPECKER_DISPATCH_TOKEN", "")
    if args.apply and not token:
        parser.error("--apply requires MARQDO_GIT_TOKEN")
    try:
        if args.published_after:
            timestamp(args.published_after)
    except ReconcileError as error:
        parser.error(str(error))
    try:
        report = reconcile(Gitea(token, dispatch_token), args.root.resolve(), args.apply,
                           args.report_out, args.published_after, dispatch=bool(dispatch_token))
    except (OSError, ReconcileError) as error:
        print(f"reconcile: {error}", file=sys.stderr)
        return 1
    print(json.dumps(report, ensure_ascii=False, indent=2))
    return int(not report["scan_complete"] or any(
        "tracking_update" in item
        or any(task.get("registration") == "blocked" or task.get("dispatch_status") == "blocked"
               for task in item.get("consumer_tasks", []))
        for item in report["results"]))


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
