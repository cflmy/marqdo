"""Canonical evidence shared by the website projection and the release verifier."""

import json
import re

EVIDENCE_NAME = "release-evidence.json"
TARGET = re.compile(r"(x86_64-unknown-linux-gnu|x86_64-pc-windows-msvc|aarch64-apple-darwin)")


def asset_target(name: str, component: str) -> str:
    target = TARGET.search(name)
    if target:
        return target.group(1)
    if component == "std" or component.startswith("std-"):
        return "source"
    return "any"


def evidence_document(repository: str, component: str, tag: str, source_sha: str,
                      assets: list[dict], ci_url: str) -> dict:
    return {
        "repository": repository,
        "component_id": component,
        "tag": tag,
        "source_sha": source_sha,
        "ci": {"url": ci_url},
        "assets": sorted(assets, key=lambda asset: asset["name"]),
        "dependencies": [],
    }


def evidence_bytes(repository: str, component: str, tag: str, source_sha: str,
                   assets: list[dict], ci_url: str) -> bytes:
    document = evidence_document(repository, component, tag, source_sha, assets, ci_url)
    return json.dumps(document, ensure_ascii=False, sort_keys=True, separators=(",", ":")).encode("utf-8")
