#!/usr/bin/env python3
"""Verify published GitHub component releases and emit reconcile facts.

The root repository is the only producer of the public download data. The
existing reconcile contract was written for the internal Gitea/Woodpecker era;
GitHub Actions is now the only authoritative CI/CD, so component releases are
published on the six public repositories. This tool verifies those GitHub
releases from their public facts only and emits the reconcile document that
``scripts/project-release.py`` consumes:

* the tag resolves to one commit (annotated tags are peeled);
* every asset is downloaded anonymously and its size and SHA-256 are measured;
* every ``.sha256`` sidecar matches the archive it names;
* ``release-identity.txt`` names the same component, version and source commit;
* a deterministic ``release-evidence.json`` index is emitted for the release.

It is read-only: it never tags, uploads, publishes or promotes anything. The
evidence index it emits is uploaded as a new release asset by the caller, and
the same bytes/digest are recorded in the report.
"""

from __future__ import annotations

import argparse
import hashlib
import http.client
import json
import re
import sys
import time
import urllib.error
import urllib.request
from pathlib import Path

from release_evidence import EVIDENCE_NAME, asset_target, evidence_bytes, evidence_document

GITHUB_API = "https://api.github.com"
GITHUB = "https://github.com"
SHA = re.compile(r"[0-9a-f]{40}")
HEX = re.compile(r"[a-f0-9]{64}")
BASENAME = re.compile(r"[A-Za-z0-9][A-Za-z0-9._+-]{0,254}")
REPOSITORIES = {
    "cflmy/marqdo-cli": "cli",
    "cflmy/marqdo-std": "std",
    "cflmy/marqdo-app": "app-harness",
}
TOOL_COMPONENTS = {"view", "knowledge", "prove", "lint", "conformance"}
USER_AGENT = "marqdo-release-facts/1"


class FactsError(Exception):
    pass


def require(condition: bool, message: str) -> None:
    if not condition:
        raise FactsError(message)


def request_json(url: str, token: str | None) -> dict:
    headers = {"Accept": "application/vnd.github+json", "User-Agent": USER_AGENT}
    if token:
        headers["Authorization"] = f"Bearer {token}"
    try:
        with urllib.request.urlopen(urllib.request.Request(url, headers=headers), timeout=60) as response:
            return json.loads(response.read().decode())
    except (urllib.error.HTTPError, urllib.error.URLError, OSError, ValueError) as error:
        raise FactsError(f"cannot read {url}: {error}") from None


def anonymous_bytes(url: str, limit: int = 64 * 1024 * 1024) -> bytes:
    """Download a release asset without credentials (public read-back).

    The public read-back must be anonymous, so it cannot use a token; a shared
    network can still reset a connection, so transient transport errors are
    retried a bounded number of times before the release is reported unverified.
    """
    last: Exception | None = None
    for attempt in range(4):
        if attempt:
            time.sleep(2 ** attempt)
        try:
            with urllib.request.urlopen(
                    urllib.request.Request(url, headers={"User-Agent": USER_AGENT}), timeout=300) as response:
                chunks = []
                length = 0
                while chunk := response.read(1024 * 1024):
                    length += len(chunk)
                    require(length <= limit, f"asset exceeds the verification limit: {url}")
                    chunks.append(chunk)
                return b"".join(chunks)
        except urllib.error.HTTPError as error:
            if error.code in {403, 404}:
                raise FactsError(f"anonymous download failed for {url}: HTTP {error.code}") from None
            last = error
        except (urllib.error.URLError, OSError, http.client.HTTPException) as error:
            last = error
    raise FactsError(f"anonymous download failed for {url}: {last}") from None


def release_source_sha(repository: str, tag: str, token: str | None) -> str:
    reference = request_json(f"{GITHUB_API}/repos/{repository}/git/ref/tags/{tag}", token)
    target = reference.get("object") or {}
    sha, kind = target.get("sha"), target.get("type")
    require(isinstance(sha, str) and SHA.fullmatch(sha), f"{repository} {tag}: invalid tag target")
    if kind == "tag":
        annotated = request_json(f"{GITHUB_API}/repos/{repository}/git/tags/{sha}", token)
        target = annotated.get("object") or {}
        sha, kind = target.get("sha"), target.get("type")
    require(kind == "commit" and isinstance(sha, str) and SHA.fullmatch(sha),
            f"{repository} {tag}: tag does not peel to a commit")
    return sha


def parse_identity(data: bytes) -> dict:
    text = data.decode("utf-8", "strict")
    fields = {}
    for line in text.splitlines():
        if not line.strip():
            continue
        key, _, value = line.partition("=")
        require(key in {"component", "version", "source_sha", "platform", "run_url"},
                f"release-identity.txt: unexpected field {key!r}")
        fields[key] = value
    require(set(fields) == {"component", "version", "source_sha", "platform", "run_url"},
            "release-identity.txt: missing identity fields")
    require(SHA.fullmatch(fields["source_sha"]), "release-identity.txt: invalid source_sha")
    require(re.fullmatch(r"https://github\.com/cflmy/[A-Za-z0-9-]+/actions/runs/[0-9]+", fields["run_url"])
            is not None, "release-identity.txt: invalid run_url")
    require(BASENAME.fullmatch(fields["platform"]), "release-identity.txt: invalid platform")
    return fields


def unique_fields(pairs: list[tuple[str, object]]) -> dict:
    fields: dict = {}
    for key, value in pairs:
        require(key not in fields, f"{EVIDENCE_NAME}: duplicate field {key!r}")
        fields[key] = value
    return fields


def verify_published_evidence(data: bytes, expected: dict, ci: dict,
                              platform: str, dependencies: list[dict]) -> list[dict]:
    label = f"{expected['repository']} {expected['tag']}: published {EVIDENCE_NAME}"
    try:
        document = json.loads(data.decode("utf-8"), object_pairs_hook=unique_fields)
    except ValueError as error:
        raise FactsError(f"{label} does not match the frozen assets: {error}") from error
    require(isinstance(document, dict), f"{label} must be a JSON object")

    # Some published indexes record the CI source and run number alongside the
    # URL, and use the verified release-identity platform for the whole set.
    if document.get("ci") == ci:
        expected = {**expected, "ci": ci}
        original_targets = [dict(asset, target=platform) for asset in expected["assets"]]
        if document.get("assets") == original_targets:
            expected["assets"] = original_targets
    if document.get("dependencies") == dependencies:
        expected = {**expected, "dependencies": dependencies}
    require(json.dumps(document, sort_keys=True) == json.dumps(expected, sort_keys=True),
            f"{label} does not match the frozen assets")
    return expected["assets"]


def report_entry(repository: str, component: str, version: str, tag: str, source_sha: str,
                 published_at: str, ci: dict, assets: list[dict], evidence: bytes) -> dict:
    digest = hashlib.sha256(evidence).hexdigest()
    base = f"{GITHUB}/{repository}/releases/download/{tag}"
    evidence_url = f"{base}/{EVIDENCE_NAME}"
    items = []
    for asset in assets:
        items.append({
            "download_url": f"{base}/{asset['name']}",
            "name": asset["name"],
            "sha256": asset["sha256"],
            "size": asset["size"],
            "target": asset["target"],
        })
    return {
        "repository": repository,
        "component": component,
        "version": version,
        "tag": tag,
        "status": "tracked",
        "source_sha": source_sha,
        "index_sha256": digest,
        "evidence_url": evidence_url,
        "published_at": published_at,
        "ci": ci,
        "assets": sorted(items, key=lambda item: item["name"]),
        "dependencies": [],
        "evidence_assets": sorted(
            [{"name": asset["name"], "size": asset["size"], "sha256": asset["sha256"],
              "target": asset["target"]} for asset in assets], key=lambda asset: asset["name"]),
        "evidence": evidence,
    }


def verify_release(spec: dict, token: str | None) -> dict:
    repository = spec.get("repository")
    component = spec.get("component")
    version = spec.get("version")
    tag = spec.get("tag")
    require(repository in REPOSITORIES or repository in {"cflmy/marqdo-ext", "cflmy/marqdo-tool"},
            f"unsupported release repository {repository!r}")
    require(isinstance(component, str) and BASENAME.fullmatch(component), "invalid component id")
    require(isinstance(version, str) and re.fullmatch(r"[0-9]+\.[0-9]+\.[0-9]+(?:-[0-9A-Za-z.-]+)?", version),
            f"{component}: invalid version {version!r}")
    require(tag == f"{component}-v{version}" or (component == "cli" and tag == f"v{version}")
            or (component == "std" and tag == f"stdlib-v{version}")
            or (component == "app-harness" and tag == f"mqdh-v{version}"),
            f"{component}: unexpected tag {tag!r} for version {version}")

    release = request_json(f"{GITHUB_API}/repos/{repository}/releases/tags/{tag}", token)
    require(release.get("tag_name") == tag, f"{repository} {tag}: release tag mismatch")
    require(release.get("draft") is False, f"{repository} {tag}: release is still a draft")
    source_sha = release_source_sha(repository, tag, token)
    assets = [asset for asset in release.get("assets") or [] if isinstance(asset, dict)]
    require(assets, f"{repository} {tag}: release has no assets")
    names = [asset.get("name") for asset in assets]
    require(all(isinstance(name, str) and BASENAME.fullmatch(name) for name in names),
            f"{repository} {tag}: unsafe asset name")
    require(len(set(names)) == len(names), f"{repository} {tag}: duplicate asset names")

    measured: dict[str, dict] = {}
    for asset in assets:
        name = asset["name"]
        data = anonymous_bytes(asset["browser_download_url"])
        digest = hashlib.sha256(data).hexdigest()
        require(int(asset["size"]) == len(data), f"{repository} {tag}: size mismatch for {name}")
        measured[name] = {"name": name, "size": len(data), "sha256": digest, "data": data}
    identity = measured.get("release-identity.txt")
    require(identity is not None, f"{repository} {tag}: release-identity.txt is missing")
    fields = parse_identity(identity["data"])
    require((fields["component"], fields["version"]) == (component, version),
            f"{repository} {tag}: identity component/version mismatch")
    require(fields["source_sha"] == source_sha,
            f"{repository} {tag}: identity source {fields['source_sha']} != tag commit {source_sha}")
    run_id = int(fields["run_url"].rsplit("/", 1)[1])
    ci = {"pipeline_number": run_id, "url": fields["run_url"], "source_sha": source_sha}

    for name, item in measured.items():
        if not name.endswith(".sha256"):
            continue
        if name == "FILES.sha256":
            # A package-owned file manifest: one digest per archived file, not a
            # sidecar for a single release asset. It is published as-is.
            continue
        target = name.removesuffix(".sha256")
        require(target in measured, f"{repository} {tag}: checksum {name} names a missing asset")
        expected = item["data"].decode("ascii", "strict").split()[0].lower()
        require(HEX.fullmatch(expected) and measured[target]["sha256"] == expected,
                f"{repository} {tag}: checksum {name} does not match {target}")
    evidence_assets = [
        {"name": name, "size": item["size"], "sha256": item["sha256"],
         "target": asset_target(name, component)}
        for name, item in measured.items()
        if name != EVIDENCE_NAME
    ]
    dependencies = []
    if component in TOOL_COMPONENTS or REPOSITORIES.get(repository) == "cli":
        dependencies = [spec.get("dependency", {})] if spec.get("dependency") else []
    existing_index = measured.get(EVIDENCE_NAME)
    if existing_index:
        evidence = existing_index["data"]
        expected = evidence_document(repository, component, tag, source_sha, evidence_assets, ci["url"])
        evidence_assets = verify_published_evidence(evidence, expected, ci, fields["platform"], dependencies)
    else:
        evidence = evidence_bytes(repository, component, tag, source_sha, evidence_assets, ci["url"])
    entry = report_entry(repository, component, version, tag, source_sha,
                         release.get("published_at") or release.get("created_at"),
                         ci, evidence_assets, evidence)
    entry["dependencies"] = dependencies
    entry["evidence_size"] = len(evidence)
    return entry


def main(argv: list[str]) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--spec", type=Path, required=True,
                        help="JSON document with a releases list: repository/component/version/tag")
    parser.add_argument("--root-sha", required=True, help="internal root commit the facts belong to")
    parser.add_argument("--out-report", type=Path, required=True)
    parser.add_argument("--evidence-dir", type=Path, required=True,
                        help="directory for the generated release-evidence.json indexes")
    args = parser.parse_args(argv)
    token = None
    try:
        spec = json.loads(args.spec.read_text(encoding="utf-8"))
    except (OSError, ValueError) as error:
        print(f"verify-release-facts: cannot read spec: {error}", file=sys.stderr)
        return 1
    try:
        require(SHA.fullmatch(args.root_sha), "--root-sha must be a full commit SHA")
        releases = spec.get("releases")
        require(isinstance(releases, list) and releases, "spec has no releases")
        args.evidence_dir.mkdir(parents=True, exist_ok=True)
        results = []
        for item in releases:
            entry = verify_release(item, token)
            evidence_path = args.evidence_dir / f"{entry['component']}-{entry['version']}-{EVIDENCE_NAME}"
            existing = evidence_path.read_bytes() if evidence_path.exists() else None
            require(existing is None or existing == entry["evidence"],
                    f"{evidence_path}: existing evidence differs from the verified facts")
            evidence_path.write_bytes(entry["evidence"])
            result = {key: value for key, value in entry.items()
                      if key not in {"evidence", "evidence_size", "evidence_assets"}}
            results.append(result)
            print(f"verified {entry['repository']} {entry['tag']} "
                  f"assets={len(entry['evidence_assets'])} evidence={entry['index_sha256']}")
        report = {"schema": "marqdo.release-reconcile.v1", "schema_version": 1,
                  "scan_complete": True, "root_sha": args.root_sha, "results": results}
        args.out_report.write_text(json.dumps(report, ensure_ascii=False, indent=2, sort_keys=True) + "\n",
                                   encoding="utf-8")
        print(f"wrote {args.out_report} ({len(results)} releases)")
        return 0
    except (FactsError, OSError) as error:
        print(f"verify-release-facts: {error}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
