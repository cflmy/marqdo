#!/usr/bin/env python3
"""Project the public release snapshot from verified release facts.

The root repository is the only producer of the public recommendation data.
This script combines three real inputs and refuses to guess anything:

1. `scripts/reconcile-releases.py --plan --report-out` facts: the tag -> source
   SHA, `release-evidence.json` digest and asset bytes were verified against
   Gitea and Woodpecker for the exact published release;
2. an acceptance record under `docs/release-acceptance/`: the maintainer-approved
   product x platform x version x capability scope. Its components must be
   pinned by the root Git tree at exactly the published source SHA and its
   Bundle dependencies must match the root gitlinks;
3. the recursive component catalog at the projected root commit
   (`components.toml` + gitlinks + `.gitmodules`).

Output follows the website's existing read-only contract
(`/data/current.json` pointer plus one immutable
`/data/snapshots/<sha256>.json`). The script never tags, publishes, writes to
Gitea or promotes a component release; it only emits the projection bytes and
fails closed when a fact is missing or inconsistent.

Usage:

    python3 scripts/project-release.py \
        --root . \
        --root-sha "$(git rev-parse HEAD)" \
        --reconcile-report reconcile-report.json \
        --acceptance docs/release-acceptance/marqdo-linux-x86_64-3.0.0-rc.7.json \
        --generated-at 2026-12-02T06:30:00Z \
        --revision 0 \
        --out-dir dist/public-data
"""

from __future__ import annotations

import argparse
import datetime
import hashlib
import json
import re
import sys
import tomllib
from pathlib import Path

import impact

FORGE = "https://git.cflmy.cn"
CI = "https://github.com/cflmy/marqdo/actions"
SNAPSHOT_SCHEMA_VERSION = 1
POINTER_SCHEMA_VERSION = 1
ACCEPTANCE_SCHEMA = "marqdo.release-acceptance"
ACCEPTANCE_SCHEMA_VERSION = 1
RECONCILE_SCHEMA = "marqdo.release-reconcile.v1"
SHA = re.compile(r"[0-9a-f]{40}")
HEX = re.compile(r"[a-f0-9]{64}")
ID = re.compile(r"[a-zA-Z0-9][a-zA-Z0-9._:@/+~-]{0,199}")
BASENAME = re.compile(r"[a-zA-Z0-9][a-zA-Z0-9._+~-]{0,199}")
TAG = re.compile(r"(?:mqdh-)?v[0-9]+\.[0-9]+\.[0-9]+(?:-[0-9A-Za-z.-]+)?")
CHANNELS = ("stable", "alpha", "beta", "rc")
PRODUCTS = ("marqdo", "mqdh")
KINDS = ("core", "tool", "stdlib", "extension", "domain", "app", "test")
STATES = ("active", "planned")
RELEASES = ("base", "optional", "none")
DECISIONS = ("accepted", "rejected")
# Public repositories whose verified GitHub releases may be appended to an
# already published snapshot. GitHub is the original release channel; the
# legacy `git.cflmy.cn` rows of an earlier snapshot are superseded in place when
# the same component version is re-published from the public repository.
PUBLIC_RELEASE_REPOSITORIES = (
    "cflmy/marqdo-cli", "cflmy/marqdo-std", "cflmy/marqdo-app",
    "cflmy/marqdo-ext", "cflmy/marqdo-tool",
)
TOOL_COMPONENTS = {"conformance", "view", "knowledge", "prove", "lint"}
STD_COMPONENT_PREFIX = "std-"


class ProjectionError(Exception):
    pass


def fail(message: str) -> "NoReturn":
    raise ProjectionError(message)


def require(condition: bool, message: str) -> None:
    if not condition:
        fail(message)


def official_url(value, what: str) -> str:
    require(isinstance(value, str), f"{what} must be a string")
    prefix = value.split("//", 1)[0] if "//" in value else ""
    require(prefix == "https:", f"{what} must be https: {value!r}")
    require(not any(ch in value for ch in "%\\ "), f"{what} must not contain encoded/space paths")
    origin = value.split("/", 3)[:3]
    require("/".join(origin) in (FORGE, CI, "https://marqdo.com", "https://github.com"),
            f"{what} has a non-official origin: {value}")
    require(not value.endswith("/") or value.count("/") > 3, f"{what} must name a path")
    return value


def read_json(path: Path) -> dict:
    try:
        value = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, UnicodeDecodeError, json.JSONDecodeError) as error:
        fail(f"cannot read {path}: {error}")
    require(isinstance(value, dict), f"{path} must contain a JSON object")
    return value


def stamp(value: str, what: str) -> str:
    try:
        parsed = datetime.datetime.fromisoformat(value.replace("Z", "+00:00"))
    except (AttributeError, TypeError, ValueError) as error:
        fail(f"{what} is not ISO-8601: {error}")
    require(parsed.tzinfo is not None, f"{what} must carry a time zone")
    return value


def utc_z(value: str, what: str) -> str:
    """Normalize an ISO-8601 timestamp to the website contract (`...Z`)."""
    stamp(value, what)
    parsed = datetime.datetime.fromisoformat(value.replace("Z", "+00:00")).astimezone(datetime.timezone.utc)
    return parsed.replace(microsecond=0).isoformat().replace("+00:00", "Z")


def channel_of(version: str) -> str:
    require(isinstance(version, str) and TAG.fullmatch(f"v{version}"), f"invalid release version {version!r}")
    suffix = version.split("-", 1)[1] if "-" in version else ""
    if not suffix:
        return "stable"
    label = suffix.split(".", 1)[0]
    require(label in ("alpha", "beta", "rc"), f"unknown prerelease label {label!r}")
    return label


def load_acceptance(path: Path) -> dict:
    record = read_json(path)
    required = {
        "schema", "schema_version", "product", "channel", "version", "platform",
        "root_base_sha", "acceptance_url", "root_release_url", "install_guide_url",
        "components", "enabled_capabilities", "excluded_capabilities",
        "required_gates", "deferred", "decision", "reviewer", "accepted_at",
    }
    require(set(record) >= required, f"{path}: missing acceptance fields {sorted(required - set(record))}")
    extra = set(record) - required - {"notes"}
    require(not extra, f"{path}: unknown acceptance fields {sorted(extra)}")
    require(record["schema"] == ACCEPTANCE_SCHEMA and record["schema_version"] == ACCEPTANCE_SCHEMA_VERSION,
            f"{path}: unsupported acceptance schema")
    require(record["product"] in PRODUCTS, f"{path}: invalid product")
    require(record["channel"] in CHANNELS, f"{path}: invalid channel")
    require(channel_of(record["version"]) == record["channel"],
            f"{path}: channel {record['channel']} does not match version {record['version']}")
    require(record["decision"] in DECISIONS, f"{path}: invalid decision")
    stamp(record["accepted_at"], f"{path}: accepted_at")
    require(isinstance(record["reviewer"], str) and record["reviewer"].strip(), f"{path}: reviewer is required")
    for field in ("acceptance_url", "root_release_url", "install_guide_url"):
        official_url(record[field], f"{path}: {field}")
    require(isinstance(record["root_base_sha"], str) and SHA.fullmatch(record["root_base_sha"]),
            f"{path}: root_base_sha must be a full commit SHA")
    platform = record["platform"]
    require(isinstance(platform, dict) and set(platform) >= {"target", "os", "arch"},
            f"{path}: platform needs target/os/arch")
    require(isinstance(platform["target"], str) and BASENAME.fullmatch(platform["target"]),
            f"{path}: invalid platform target")
    require(isinstance(platform.get("minimum_runtime"), str), f"{path}: platform.minimum_runtime is required")
    require(isinstance(record["enabled_capabilities"], list) and record["enabled_capabilities"],
            f"{path}: enabled_capabilities is required")
    require(isinstance(record["excluded_capabilities"], list), f"{path}: excluded_capabilities must be a list")
    require(isinstance(record["components"], list) and record["components"], f"{path}: components are required")
    require(isinstance(record["required_gates"], dict), f"{path}: required_gates must be an object")
    require(isinstance(record["deferred"], list), f"{path}: deferred must be a list")
    for item in record["deferred"]:
        require(isinstance(item, dict) and set(item) >= {"item", "state", "scope", "tracker", "reason", "risk", "revisit"},
                f"{path}: deferred item is missing fields")
        official_url(item["tracker"], f"{path}: deferred tracker")
    for component in record["components"]:
        require(isinstance(component, dict) and set(component) >= {"id", "release"},
                f"{path}: accepted component needs id/release")
        release = component["release"]
        require(isinstance(release, dict) and set(release) >= {"repository", "tag", "source_sha", "index_sha256"},
                f"{path}: accepted release needs repository/tag/source_sha/index_sha256")
        require(isinstance(release["repository"], str) and re.fullmatch(r"cflmy/[A-Za-z0-9-]+", release["repository"]),
                f"{path}: invalid release repository")
        release_version = release.get("version", record["version"])
        require(isinstance(release_version, str) and TAG.fullmatch(f"v{release_version}"),
                f"{path}: invalid accepted release version")
        require(set(release) <= {"repository", "tag", "source_sha", "index_sha256", "version",
                                 "projection_source_sha"},
                f"{path}: accepted release has unknown fields")
        require(isinstance(release["tag"], str) and BASENAME.fullmatch(release["tag"]),
                f"{path}: invalid release tag")
        require(isinstance(release["source_sha"], str) and SHA.fullmatch(release["source_sha"]),
                f"{path}: invalid release source SHA")
        require(isinstance(release["index_sha256"], str) and HEX.fullmatch(release["index_sha256"]),
                f"{path}: invalid release evidence digest")
        require(isinstance(record["platform"]["target"], str), f"{path}: missing platform target")
    return record


def load_report(path: Path) -> dict:
    report = read_json(path)
    require(report.get("schema") == RECONCILE_SCHEMA and report.get("schema_version") == 1,
            f"{path}: unsupported reconcile report")
    require(report.get("scan_complete") is True, f"{path}: release scan is not complete")
    require(isinstance(report.get("root_sha"), str) and SHA.fullmatch(report["root_sha"]),
            f"{path}: invalid root_sha")
    require(isinstance(report.get("results"), list), f"{path}: results must be a list")
    return report


def select_component(graph: dict[str, dict], component_id: str, pins: dict[str, str]) -> dict:
    require(component_id in graph, f"acceptance names unknown component {component_id!r}")
    require(component_id in pins, f"component {component_id!r} has no gitlink")
    return graph[component_id]


def verified_release(report: dict, repository: str, tag: str) -> dict:
    matches = [item for item in report["results"]
               if item.get("repository") == repository and item.get("tag") == tag]
    require(len(matches) == 1, f"reconcile report does not contain exactly one {repository} {tag}")
    entry = matches[0]
    require(entry.get("status") in {"pending", "tracked"},
            f"{repository} {tag} is not a verified release: {entry.get('status')} {entry.get('error', '')}".strip())
    return entry


def normalize(entry: dict) -> dict:
    """Drop the reconcile bookkeeping and keep the verified public facts."""
    return {
        "repository": entry["repository"],
        "tag": entry["tag"],
        "source_sha": entry["source_sha"],
        "index_sha256": entry["index_sha256"],
        "evidence_url": entry.get("evidence_url"),
        "ci": entry["ci"],
        "assets": sorted(entry["assets"], key=lambda asset: asset["name"]),
        "dependencies": sorted(entry["dependencies"], key=lambda dep: dep["id"]),
        "published_at": entry["published_at"],
    }


def validate(acceptance: dict, report: dict, graph: dict[str, dict], pins: dict[str, str]) -> list[dict]:
    require(acceptance["decision"] == "accepted", "only an accepted record can be projected")
    target = acceptance["platform"]["target"]
    releases = []
    covered = set()
    for component in acceptance["components"]:
        component_id = component["id"]
        identity = select_component(graph, component_id, pins)
        require(identity["state"] == "active", f"component {component_id!r} is not active")
        release = component["release"]
        version = release.get("version", acceptance["version"])
        kind = identity["kind"]
        expected_tag = expected_public_tag(component_id, version, kind)
        require(release["tag"] == expected_tag,
                f"{component_id}: {kind} release tag {release['tag']} != {expected_tag}")
        public_repositories = {expected_public_repository(component_id, kind)}
        if component_id == "app-harness":
            # Older approved application records name the original leaf repository.
            public_repositories.add("cflmy/marqdo-app-harness")
        require(release["repository"] in public_repositories,
                f"{component_id}: release repository does not match the public catalog")
        pinned = pins[component_id]
        projected = release.get("projection_source_sha", release["source_sha"])
        require(pinned == projected,
                f"{component_id}: projection source {projected} != root gitlink {pinned}")
        entry = normalize(verified_release(report, release["repository"], release["tag"]))
        require(entry["source_sha"] == release["source_sha"],
                f"{component_id}: reconcile source SHA mismatch")
        require(entry["index_sha256"] == release["index_sha256"],
                f"{component_id}: release evidence digest mismatch")
        evidence_url = entry["evidence_url"]
        if evidence_url is not None:
            require(evidence_url in expected_public_evidence(release["repository"], component_id,
                                                            version, kind, expected_tag),
                    f"{component_id}: unexpected public evidence URL {evidence_url}")
        accepted_assets = component.get("assets")
        published = {(item["name"], item["size"], item["sha256"], item["target"]) for item in entry["assets"]}
        if accepted_assets is not None:
            require(isinstance(accepted_assets, list) and accepted_assets,
                    f"{component_id}: assets must be a non-empty list")
            accepted = {(item.get("name"), item.get("size"), item.get("sha256"), item.get("target"))
                        for item in accepted_assets}
            require(accepted <= published,
                    f"{component_id}: accepted assets do not match the published release")
            scope = [item for item in entry["assets"]
                     if (item["name"], item["size"], item["sha256"], item["target"]) in accepted]
        else:
            scope = list(entry["assets"])
        # A release can ship installers for several platforms. One acceptance
        # record covers exactly one product x platform x version scope, so the
        # archive/installer assets it selects must belong to its own platform;
        # manifests, checksums and evidence stay platform-agnostic.
        platform_assets = [item for item in scope
                           if asset_kind(item["name"]) in ("archive", "installer")]
        require(platform_assets,
                f"{component_id}: accepted scope has no archive or installer for {target}")
        expected_target = "source" if component_id == "std" else target
        for asset in platform_assets:
            if kind == "extension" and asset["target"] in ("any", "source"):
                continue
            require(asset["target"] == expected_target,
                    f"{component_id}: asset {asset['name']} target {asset['target']} != {expected_target}")
        for dependency in entry["dependencies"]:
            require(dependency["id"] in graph, f"{component_id}: unknown Bundle dependency {dependency['id']!r}")
            require(pins.get(dependency["id"]) == dependency["source_sha"],
                    f"{component_id}: Bundle dependency {dependency['id']} {dependency['source_sha']} "
                    f"!= root gitlink {pins.get(dependency['id'])}")
        covered.add(component_id)
        releases.append({**entry, "accepted_assets": scope, "component": component_id,
                         "kind": kind, "version": version})

    # Every declared requirement of an accepted component must be covered by
    # another accepted release or by a verified Bundle dependency.
    dependencies = {dep["id"] for release in releases for dep in release["dependencies"]}
    required = set()
    for component_id in covered:
        required |= close_over(graph, component_id) - {component_id}
    missing = required - covered - dependencies
    require(not missing, f"accepted scope misses required components: {sorted(missing)}")
    return releases


def close_over(graph: dict[str, dict], component_id: str) -> set[str]:
    seen: set[str] = set()
    pending = list(graph[component_id].get("requires", []))
    while pending:
        current = pending.pop()
        require(current in graph, f"unknown component reference {current!r}")
        if current in seen:
            continue
        seen.add(current)
        pending.extend(graph[current].get("requires", []))
    return seen


def load_components(repo: Path, revision: str) -> tuple[list[dict], dict[str, str]]:
    rows: list[dict] = []
    pins: dict[str, str] = {}
    seen: set[str] = set()

    def walk(path: Path, sha: str, depth: int) -> None:
        catalog = impact.public_components(impact.read_catalog(path, sha, "root" if depth == 0 else path.name))
        entries = impact.tree_entries(path, sha)
        urls = impact.submodule_urls(path, sha)
        for component in catalog:
            component_id = component.get("id")
            component_path = component.get("path")
            require(isinstance(component_id, str) and ID.fullmatch(component_id), f"invalid component id {component_id!r}")
            require(isinstance(component_path, str) and component_path, f"{component_id}: invalid path")
            require(component_id not in seen, f"duplicate component id {component_id}")
            seen.add(component_id)
            require(component.get("kind") in KINDS, f"{component_id}: invalid kind")
            require(component.get("state") in STATES, f"{component_id}: invalid state")
            require(component.get("release") in RELEASES, f"{component_id}: invalid release class")
            require(isinstance(component.get("scope"), str) and component["scope"].strip(), f"{component_id}: missing scope")
            requires = component.get("requires", [])
            checks_with = component.get("checks_with", [])
            require(isinstance(requires, list) and isinstance(checks_with, list), f"{component_id}: invalid references")
            mode_sha = entries.get(component_path)
            pin = mode_sha[1] if mode_sha and mode_sha[0] == "160000" else None
            row = {
                "id": component_id,
                "kind": component["kind"],
                "state": component["state"],
                "scope": component["scope"],
                "requires": list(requires),
                "checks_with": list(checks_with),
                "release": component["release"],
                "repository": (urls.get(component_path) or "").removesuffix(".git") or None,
            }
            rows.append(row)
            if pin:
                pins[component_id] = pin
            if component["kind"] == "domain" and depth == 0 and pin:
                domain = path / component_path
                require((domain / ".git").exists(),
                        f"active domain {component_id} cannot be expanded: missing checkout")
                walk(domain, pin, depth + 1)

    walk(repo, revision, 0)
    by_id = {row["id"]: row for row in rows}
    for row in rows:
        for reference in row["requires"] + row["checks_with"]:
            require(reference in by_id, f"{row['id']}: dangling component reference {reference!r}")
        if row["state"] == "active":
            require(row["repository"], f"active component {row['id']} has no public repository")
    return rows, pins


def release_id(component_id: str, version: str) -> str:
    return f"{component_id}-{version}"


INSTALLER_SUFFIXES = (".deb", ".rpm", ".exe", ".msi", ".dmg", ".pkg", ".appimage")
RUNTIME_LABELS = {
    "x86_64-unknown-linux-gnu": "Linux x86_64",
    "x86_64-pc-windows-msvc": "Windows x64",
    "aarch64-apple-darwin": "macOS Apple Silicon",
}


RUNTIME_MINIMUMS = {
    "x86_64-unknown-linux-gnu": "glibc 2.39 (Ubuntu 24.04 / Debian 12)",
    "x86_64-pc-windows-msvc": "Windows 10 22H2 / Windows 11 x64",
    "aarch64-apple-darwin": "macOS 11+",
}


def runtime_label(target: str) -> str:
    return RUNTIME_LABELS.get(target, target)


def runtime_requirements(target: str) -> list[str]:
    """Platform runtime facts for one archive target, independent of any record."""
    label = f"{runtime_label(target)} ({target})"
    minimum = RUNTIME_MINIMUMS.get(target)
    return [label] if minimum is None else [label, minimum]


def asset_kind(name: str) -> str:
    if name.startswith(("mqdh-runtime-", "mqdh-app-", "mqdh-node-")) and name.endswith((".tar.gz", ".tar.xz", ".tar.zst")):
        return "runtime-dependency"
    if name.endswith((".tar.gz", ".tar.xz", ".tar.zst", ".zip")):
        return "archive"
    if name.lower().endswith(INSTALLER_SUFFIXES):
        return "installer"
    if name.endswith(".sha256"):
        return "checksum"
    if name.endswith(".json"):
        return "evidence"
    return "manifest"


def asset_platform(kind: str, target: str) -> str:
    return ("supported" if kind in ("archive", "installer") and target not in ("any", "source")
            else "not-applicable")


def asset_target_from_name(name: str) -> str | None:
    """Return the platform triple named by an asset filename, if any."""
    for target in RUNTIME_LABELS:
        if f"-{target}." in name:
            return target
    return None


def public_asset_identity(asset: dict) -> dict:
    """Fields that pin an already published public asset to its frozen bytes."""
    return {key: asset.get(key) for key in ("asset_id", "name", "size", "sha256", "kind", "download_url")}


def independent_rows(report: dict, components: list[dict], existing: dict[str, dict],
                    repositories: set[str], refs: set[str]) -> list[dict]:
    """Verified, independently released components that are not root-accepted.

    The rows come from the same reconcile facts as accepted releases (tag ->
    SHA, same-SHA CI, evidence digest, asset bytes). They are exposed for
    discovery as ``integration_state: pending`` and never enter an offer,
    recommendation or download list; root acceptance stays a separate fact.
    """
    by_component = {component["id"]: component for component in components}
    rows: list[dict] = []
    for entry in report["results"]:
        if not isinstance(entry, dict):
            continue
        if entry.get("repository") not in repositories:
            continue
        if entry.get("status") not in {"pending", "tracked"}:
            continue
        component_id = entry.get("component")
        require(component_id in by_component,
                f"independent release names unknown component {component_id!r}")
        kind = by_component[component_id]["kind"]
        require(kind != "app", f"application release {component_id} must go through acceptance")
        tag = entry.get("tag")
        require(isinstance(tag, str) and tag.startswith("v"), f"invalid independent tag {tag!r}")
        version = tag[1:]
        require(basename_ok(version), f"invalid independent version {version!r}")
        rid = release_id(component_id, version)
        if rid in existing:
            continue
        source_sha = entry.get("source_sha")
        index_sha256 = entry.get("index_sha256")
        ci = entry.get("ci")
        published_at = entry.get("published_at")
        require(isinstance(source_sha, str) and SHA.fullmatch(source_sha),
                f"{component_id}: invalid independent source SHA")
        require(isinstance(index_sha256, str) and HEX.fullmatch(index_sha256),
                f"{component_id}: invalid independent evidence digest")
        require(isinstance(ci, dict) and isinstance(ci.get("url"), str),
                f"{component_id}: missing independent CI evidence")
        asset_rows = []
        archive_ids = []
        for asset in entry.get("assets") or []:
            require(isinstance(asset, dict), f"{component_id}: invalid independent asset")
            name = asset.get("name")
            require(isinstance(name, str) and BASENAME.fullmatch(name),
                    f"{component_id}: invalid independent asset name")
            kind_name = asset_kind(name)
            aid = f"{rid}-{name}"
            require(ID.fullmatch(aid), f"{component_id}: invalid independent asset id {aid}")
            row = {
                "asset_id": aid,
                "name": name,
                "size": asset["size"],
                "sha256": asset["sha256"],
                "target": asset["target"],
                "kind": kind_name,
                "download_url": f"{FORGE}/{entry['repository']}/releases/download/{tag}/{name}",
                "platform_status": asset_platform(kind_name, asset["target"]),
                "runtime_requirements": [],
                "signature_state": "unsigned",
            }
            asset_rows.append(row)
            if kind_name == "archive":
                archive_ids.append(aid)
        require(archive_ids, f"{component_id}: independent release has no archive asset")
        require(asset_rows, f"{component_id}: independent release has no assets")
        rows.append({
            "release_id": rid,
            "component_id": component_id,
            "version": version,
            "tag": tag,
            "channel": channel_of(version),
            "source_sha": source_sha,
            "published_at": utc_z(published_at, "published_at"),
            "release_url": f"{FORGE}/{entry['repository']}/releases/tag/{tag}",
            "evidence_url": f"{FORGE}/{entry['repository']}/releases/download/{tag}/release-evidence.json",
            "evidence_sha256": index_sha256,
            "distribution_state": "available",
            "integration_state": "pending",
            "assets": asset_rows,
        })
        refs.update({rows[-1]["release_url"], rows[-1]["evidence_url"], ci["url"]})
    return rows


def basename_ok(value: str) -> bool:
    return BASENAME.fullmatch(value) is not None


def build_snapshot(acceptances: list[dict], report: dict, components: list[dict],
                   generated_at: str, *, include_independent: bool = False,
                   independent_repositories: set[str] | None = None) -> dict:
    """Merge one or more accepted products into the single public snapshot."""
    by_component = {component["id"]: component for component in components}
    app_components = {component["id"] for component in components if component["kind"] == "app"}
    rows: dict[str, dict] = {}
    block_assets: dict[str, list[str]] = {}
    offers: list[dict] = []
    recommendations: list[dict] = []
    refs: set[str] = set()

    for acceptance, releases in acceptances:
        version = acceptance["version"]
        channel = acceptance["channel"]
        target = acceptance["platform"]["target"]
        accepted_rows: dict[str, list[str]] = {}
        for release in releases:
            component_id = release["component"]
            release_version = release["version"]
            rid = release_id(component_id, release_version)
            asset_rows = []
            archive_ids = []
            installer_ids = []
            accepted_names = {asset["name"] for asset in release["accepted_assets"]}
            for asset in release["assets"]:
                kind = asset_kind(asset["name"])
                aid = f"{rid}-{asset['name']}"
                require(ID.fullmatch(aid), f"invalid asset id {aid}")
                status = asset_platform(kind, asset["target"])
                if status == "supported" and asset["name"] not in accepted_names:
                    status = "build-verified"
                runtime = runtime_requirements(asset["target"]) if kind == "archive" else []
                if kind == "archive" and status == "supported" and asset["target"] == target:
                    runtime = [runtime[0], acceptance["platform"]["minimum_runtime"]]
                row = {
                    "asset_id": aid,
                    "name": asset["name"],
                    "size": asset["size"],
                    "sha256": asset["sha256"],
                    "target": asset["target"],
                    "kind": kind,
                    "download_url": f"https://github.com/{release['repository']}/releases/download/{release['tag']}/{asset['name']}",
                    "platform_status": status,
                    "runtime_requirements": runtime,
                    "signature_state": "unsigned",
                }
                asset_rows.append(row)
                if asset["name"] not in accepted_names:
                    continue
                if kind == "archive":
                    archive_ids.append(aid)
                elif kind == "installer":
                    installer_ids.append(aid)
            require(archive_ids or installer_ids,
                    f"{component_id}: accepted release has no archive or installer asset")
            row = {
                "release_id": rid,
                "component_id": component_id,
                "version": release_version,
                "tag": release["tag"],
                "channel": channel_of(release_version),
                "source_sha": release["source_sha"],
                "published_at": utc_z(release["published_at"], "published_at"),
                "release_url": f"https://github.com/{release['repository']}/releases/tag/{release['tag']}",
                "evidence_url": release["evidence_url"] or (
                    f"https://github.com/{release['repository']}/releases/download/{release['tag']}/release-evidence.json"),
                "evidence_sha256": release["index_sha256"],
                "distribution_state": "available",
                "integration_state": "accepted",
                "assets": asset_rows,
            }
            existing = rows.get(rid)
            if existing is None:
                rows[rid] = row
            else:
                require({key: value for key, value in existing.items() if key != "assets"}
                        == {key: value for key, value in row.items() if key != "assets"},
                        f"release {rid} has inconsistent facts across acceptance records")
                union = {asset["asset_id"]: asset for asset in existing["assets"]}
                for asset in asset_rows:
                    merged = union.get(asset["asset_id"], asset)
                    reporting_keys = {"platform_status", "runtime_requirements"}
                    require({k: v for k, v in merged.items() if k not in reporting_keys}
                            == {k: v for k, v in asset.items() if k not in reporting_keys},
                            f"release {rid} has inconsistent asset {asset['name']} across acceptance records")
                    union[asset["asset_id"]] = asset if asset["platform_status"] == "supported" else merged
                rows[rid] = {**existing, "assets": sorted(union.values(),
                                                          key=lambda asset: asset["asset_id"])}
            block_assets[rid] = [asset["asset_id"] for asset in asset_rows if asset["name"] in accepted_names]
            accepted_rows[rid] = installer_ids or archive_ids
            refs.update({row["release_url"], row["evidence_url"], release["ci"]["url"],
                         acceptance["acceptance_url"], acceptance["root_release_url"]})

        members = []
        primary: list[str] = []
        for rid in sorted(accepted_rows):
            component_id = rows[rid]["component_id"]
            require(component_id in by_component, f"accepted release {component_id} is not in the catalog")
            application = component_id in app_components
            if application or (component_id == "cli" and acceptance["product"] == "marqdo"):
                primary.extend(accepted_rows[rid])
            if component_id == "std":
                installation = "manual"
            elif application or (component_id == "cli" and acceptance["product"] == "marqdo"):
                installation = "included"
            else:
                installation = "managed"
            members.append({
                "release_id": rid,
                "installation": installation,
                "asset_ids": block_assets[rid],
            })
        if not primary:
            for rid in sorted(accepted_rows):
                if rows[rid]["component_id"] != "std":
                    primary.extend(accepted_rows[rid])
        require(primary, f"{acceptance['product']}: accepted scope has no primary archive asset")

        offer_id = f"{acceptance['product']}-{version}-{target}"
        offers.append({
            "offer_id": offer_id,
            "product": acceptance["product"],
            "version": version,
            "channel": channel,
            "target": target,
            "acceptance_ref": acceptance["acceptance_url"],
            "root_release_ref": acceptance["root_release_url"],
            "primary_asset_ids": primary,
            "components": members,
            "supported": True,
            "distribution_state": "available",
            "known_limitations": [str(item) for item in acceptance["excluded_capabilities"]],
            "install_guide_url": acceptance["install_guide_url"],
        })
        recommendations.append({
            "product": acceptance["product"],
            "channel": channel,
            "target": target,
            "offer_id": offer_id,
        })

    if include_independent:
        independent = independent_rows(
            report, components, rows, set(independent_repositories or set()), refs)
        for row in independent:
            rows[row["release_id"]] = row

    snapshot = {
        "schema_version": SNAPSHOT_SCHEMA_VERSION,
        "snapshot_revision": None,  # filled by write_outputs
        "root_source_sha": report["root_sha"],
        "generated_at": utc_z(generated_at, "generated_at"),
        "source_evidence_refs": sorted(refs),
        "components": sorted(components, key=lambda row: row["id"]),
        "releases": sorted(rows.values(), key=lambda row: row["release_id"]),
        "offers": sorted(offers, key=lambda row: row["offer_id"]),
        "recommendations": sorted(recommendations,
                                  key=lambda row: (row["product"], row["target"], row["channel"], row["offer_id"])),
        "withdrawals": [],
    }
    return snapshot


def expected_public_repository(component_id: str, kind: str) -> str:
    """Map one catalog component to the single public repository that ships it."""
    if component_id == "cli":
        return "cflmy/marqdo-cli"
    if component_id == "std":
        return "cflmy/marqdo-std"
    if component_id == "app-harness":
        return "cflmy/marqdo-app"
    if kind == "stdlib" or component_id.startswith(STD_COMPONENT_PREFIX):
        return "cflmy/marqdo-std"
    if component_id in TOOL_COMPONENTS:
        return "cflmy/marqdo-tool"
    if kind in ("tool", "extension"):
        return "cflmy/marqdo-ext"
    fail(f"component {component_id!r} has no public release repository")


def expected_public_tag(component_id: str, version: str, kind: str) -> str:
    if kind == "core":
        return f"v{version}"
    if component_id == "std":
        return f"stdlib-v{version}"
    if kind == "app":
        return f"mqdh-v{version}"
    return f"{component_id}-v{version}"


def expected_public_evidence(repository: str, component_id: str, version: str,
                             kind: str, tag: str) -> set[str]:
    """Evidence index URLs a verified public release may name for one component."""
    base = f"https://github.com/{repository}/releases/download/{tag}"
    allowed = {f"{base}/release-evidence.json"}
    if kind == "core":
        allowed.add(f"https://github.com/cflmy/marqdo/releases/download/v{version}/release-manifest.json")
    if component_id == "std":
        allowed.add(f"{base}/bundle-evidence.json")
    return allowed


def refresh_public_snapshot(previous: Path, report: dict, root: Path, root_sha: str,
                            generated_at: str, revision: int, *,
                            allow_pending_app: bool = False) -> dict:
    """Add verified public releases while preserving earlier accepted scopes."""
    pointer = read_json(previous / "current.json")
    digest = pointer.get("sha256", "")
    require(isinstance(digest, str) and HEX.fullmatch(digest), "invalid previous snapshot digest")
    require(pointer.get("schema_version") == POINTER_SCHEMA_VERSION
            and pointer.get("revision") == revision - 1
            and pointer.get("snapshot") == f"/data/snapshots/{digest}.json",
            "previous pointer must be a schema v1 snapshot at the preceding revision")
    snapshot_path = previous / "snapshots" / f"{digest}.json"
    require(hashlib.sha256(snapshot_path.read_bytes()).hexdigest() == digest, "previous snapshot digest mismatch")
    snapshot = read_json(snapshot_path)
    require(snapshot.get("schema_version") == SNAPSHOT_SCHEMA_VERSION
            and snapshot.get("snapshot_revision") == pointer["revision"], "previous snapshot identity mismatch")
    refs = set(snapshot["source_evidence_refs"])
    releases = {row["release_id"]: row for row in snapshot["releases"]}
    components = {row["id"]: row for row in snapshot["components"]}
    if "std" not in components:
        component = next(row for row in impact.read_catalog(root, root_sha, "root") if row["id"] == "std")
        components["std"] = {key: component[key] for key in
                             ("id", "kind", "state", "scope", "requires", "checks_with", "release")}
        components["std"]["repository"] = "https://github.com/cflmy/marqdo-std"

    for entry in report["results"]:
        repository = entry.get("repository")
        require(repository in PUBLIC_RELEASE_REPOSITORIES,
                f"unexpected public release repository {repository}")
        component = entry.get("component")
        require(isinstance(component, str) and component in components,
                f"independent release names unknown component {component!r}")
        component_row = components[component]
        kind = component_row["kind"]
        require(allow_pending_app or kind != "app",
                f"application release {component!r} must go through an acceptance record")
        require(expected_public_repository(component, kind) == repository,
                f"{component}: release {repository} is not the component's public repository")
        version = entry.get("version")
        require(isinstance(version, str) and TAG.fullmatch(f"v{version}"),
                f"{component}: invalid independent version {version!r}")
        tag = entry.get("tag")
        require(tag == expected_public_tag(component, version, kind),
                f"{component}: independent tag {tag!r} != {expected_public_tag(component, version, kind)!r}")
        require(entry.get("status") in {"tracked", "pending"}, f"unverified public release: {repository}")
        require(SHA.fullmatch(entry.get("source_sha", "")) and HEX.fullmatch(entry.get("index_sha256", "")),
                f"missing source or evidence identity: {repository}")
        repo_url = f"https://github.com/{repository}"
        release_url = f"{repo_url}/releases/tag/{tag}"
        base_url = f"{repo_url}/releases/download/{tag}"
        evidence_url = entry.get("evidence_url")
        require(evidence_url in expected_public_evidence(repository, component, version, kind, tag),
                f"unexpected public evidence URL {evidence_url}")
        rid = release_id(component, version)
        existing_release = releases.get(rid)
        appended = False
        if existing_release is not None:
            if str(existing_release.get("release_url", "")).startswith(FORGE + "/"):
                # A verified GitHub release supersedes the same component
                # version's legacy internal-feed row.
                for old_url in (existing_release.get("release_url"), existing_release.get("evidence_url")):
                    if isinstance(old_url, str):
                        refs.add(old_url)
            else:
                # The same public release may receive additional platform
                # assets at the same immutable tag and source (release policy
                # 2.1). Only an identical release identity may be extended:
                # existing assets stay byte-identical and new assets are
                # unioned into the row. Source, tag, evidence and publication
                # time cannot change.
                require(existing_release.get("release_url") == release_url
                        and existing_release.get("evidence_url") == evidence_url
                        and existing_release.get("source_sha") == entry["source_sha"]
                        and existing_release.get("evidence_sha256") == entry["index_sha256"]
                        and utc_z(existing_release.get("published_at"), "published_at")
                        == utc_z(entry.get("published_at"), "published_at"),
                        f"public release identity changed: {rid}")
                appended = True
        assets = []
        for item in entry["assets"]:
            name = item["name"]
            require(basename_ok(name) and HEX.fullmatch(item["sha256"]) and type(item["size"]) is int
                    and item["size"] > 0 and item["download_url"] == f"{base_url}/{name}",
                    f"unverified attachment identity: {name}")
            kind = asset_kind(name)
            target = item["target"]
            package = kind in {"archive", "installer"}
            source_archive = (kind == "archive" and target == "source"
                              and (component == "std" or component_row["kind"] in {"stdlib", "extension"}))
            require(not package or target in RUNTIME_LABELS or source_archive,
                    f"unsupported release target: {target}")
            assets.append({
                "asset_id": f"{rid}-{name}", "name": name, "size": item["size"], "sha256": item["sha256"],
                "target": target, "kind": kind, "download_url": item["download_url"],
                "platform_status": "supported" if package and target != "source" else "not-applicable",
                "runtime_requirements": runtime_requirements(target) if package and target != "source" else [],
                "signature_state": "unsigned" if package else "unknown",
            })
        if appended:
            merged = {asset["asset_id"]: asset for asset in existing_release["assets"]}
            for asset in assets:
                prior = merged.get(asset["asset_id"])
                if prior is not None:
                    # The frozen bytes and canonical download URL cannot change.
                    require(public_asset_identity(prior) == public_asset_identity(asset),
                            f"public release asset changed: {rid}/{asset['name']}")
                    if prior != asset:
                        # Repair a legacy row whose appended platform assets were
                        # labelled with the release identity platform. The asset
                        # filename must name the corrected target; bytes stay
                        # identical.
                        require(asset_target_from_name(asset["name"]) == asset["target"],
                                f"public release asset target changed without a platform filename: "
                                f"{rid}/{asset['name']}")
                        merged[asset["asset_id"]] = asset
                else:
                    merged[asset["asset_id"]] = asset
            assets = sorted(merged.values(), key=lambda asset: asset["asset_id"])
        require(len({row["name"] for row in assets}) == len(assets) and any(
                row["kind"] in {"archive", "installer"} for row in assets), f"invalid public asset set: {rid}")
        releases[rid] = {
            "release_id": rid, "component_id": component, "version": version, "tag": tag,
            "channel": channel_of(version), "source_sha": entry["source_sha"],
            "published_at": utc_z(entry["published_at"], "published_at"),
            "release_url": release_url, "evidence_url": evidence_url, "evidence_sha256": entry["index_sha256"],
            "distribution_state": "available", "integration_state": "pending", "assets": assets,
        }
        refs.update((release_url, evidence_url))
        for url in entry.get("evidence_refs", []):
            require(isinstance(url, str) and re.fullmatch(
                r"https://github\.com/cflmy/[\w-]+/(?:actions/runs/[0-9]+|releases/download/[\w.-]+/[\w.-]+)", url),
                f"unexpected public reference {url}")
            refs.add(url)

    return {**snapshot, "root_source_sha": root_sha, "generated_at": utc_z(generated_at, "generated_at"),
            "components": sorted(components.values(), key=lambda row: row["id"]),
            "releases": sorted(releases.values(), key=lambda row: row["release_id"]),
            "source_evidence_refs": sorted(refs)}


def write_outputs(out_dir: Path, snapshot: dict, revision: int, verified_at: str,
                  *, previous: Path | None = None) -> dict:
    require(revision >= 0, "revision must be non-negative")
    pointer_path = out_dir / "current.json"
    if pointer_path.exists() or previous is not None:
        existing = read_json(pointer_path if pointer_path.exists() else previous / "current.json")
        current = existing.get("revision")
        require(isinstance(current, int) and revision == current + 1,
                f"existing pointer revision {current} requires revision {current + 1}, got {revision}")
    else:
        require(revision == 0, "first publication must use revision 0")
    snapshot["snapshot_revision"] = revision
    body = (json.dumps(snapshot, ensure_ascii=False, indent=2, sort_keys=True) + "\n").encode("utf-8")
    digest = hashlib.sha256(body).hexdigest()
    snapshot_dir = out_dir / "snapshots"
    snapshot_dir.mkdir(parents=True, exist_ok=True)
    target = snapshot_dir / f"{digest}.json"
    require(not target.exists() or target.read_bytes() == body,
            f"snapshot {digest} already exists with different bytes")
    target.write_bytes(body)
    pointer = {
        "schema_version": POINTER_SCHEMA_VERSION,
        "revision": revision,
        "snapshot": f"/data/snapshots/{digest}.json",
        "sha256": digest,
        "verified_at": utc_z(verified_at, "verified_at"),
    }
    pointer_path.write_text(json.dumps(pointer, ensure_ascii=False, indent=2, sort_keys=True) + "\n",
                            encoding="utf-8")
    return {"pointer": pointer, "snapshot_path": str(target), "revision": revision}


def main(argv: list[str]) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=Path(__file__).resolve().parents[1])
    parser.add_argument("--root-sha", required=True)
    parser.add_argument("--reconcile-report", type=Path, required=True)
    parser.add_argument("--acceptance", type=Path, action="append", default=[],
                        help="accepted product record; repeat to project several products")
    parser.add_argument("--previous-public-data", type=Path,
                        help="append verified public release rows to a previously published data directory")
    parser.add_argument("--generated-at", required=True)
    parser.add_argument("--verified-at", default=None)
    parser.add_argument("--revision", type=int, required=True)
    parser.add_argument("--include-independent-releases", action="store_true",
                        help="also expose verified component releases that root did not accept")
    parser.add_argument("--independent-repository", action="append", default=[],
                        help="owner/name whose verified non-accepted releases become pending rows (repeatable)")
    parser.add_argument("--allow-pending-app", action="store_true",
                        help="allow verified public app releases as integration_state=pending rows when refreshing a snapshot")
    parser.add_argument("--out-dir", type=Path, required=True)
    args = parser.parse_args(argv)

    root = args.root.resolve()
    root_sha = impact.resolve(root, args.root_sha)
    require(SHA.fullmatch(root_sha), "--root-sha must resolve to a full commit SHA")
    stamp(args.generated_at, "--generated-at")
    verified_at = args.verified_at or args.generated_at
    stamp(verified_at, "--verified-at")

    try:
        acceptances = [load_acceptance(path) for path in args.acceptance]
        report = load_report(args.reconcile_report)
        require(report["root_sha"] == root_sha,
                f"reconcile report root {report['root_sha']} != projected root {root_sha}")
        require(bool(acceptances) != bool(args.previous_public_data),
                "provide acceptance records or previous public data")
        for acceptance in acceptances:
            try:
                impact.git(root, "merge-base", "--is-ancestor", acceptance["root_base_sha"], root_sha)
            except impact.ImpactError:
                fail(f"root_base_sha {acceptance['root_base_sha']} is not an ancestor of {root_sha}")
        if args.previous_public_data:
            validated = []
            snapshot = refresh_public_snapshot(args.previous_public_data, report, root, root_sha,
                                               args.generated_at, args.revision,
                                               allow_pending_app=args.allow_pending_app)
        else:
            components, pins = load_components(root, root_sha)
            graph = {row["id"]: {**row, "sha": pins.get(row["id"])} for row in components}
            validated = [(acceptance, validate(acceptance, report, graph, pins))
                         for acceptance in acceptances]
            snapshot = build_snapshot(
                validated, report, components, args.generated_at,
                include_independent=args.include_independent_releases,
                independent_repositories=set(args.independent_repository or []))
        result = write_outputs(args.out_dir, snapshot, args.revision, verified_at, previous=args.previous_public_data)
    except (impact.ImpactError, ProjectionError) as error:
        print(f"project-release: {error}", file=sys.stderr)
        return 1
    print(json.dumps({"schema": "marqdo.public-release-projection.v1",
                      "root_source_sha": root_sha,
                      "products": [{"product": acceptance["product"],
                                    "version": acceptance["version"],
                                    "channel": acceptance["channel"],
                                    "target": acceptance["platform"]["target"]}
                                   for acceptance, _ in validated],
                      **result}, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
