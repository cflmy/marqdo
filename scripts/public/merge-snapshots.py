#!/usr/bin/env python3
"""Merge a current accepted snapshot with a previous public snapshot.

The accepted snapshot carries the newly accepted product scope (for example the
three CLI platforms). The previous snapshot carries verified rows for components
that are not re-accepted in this round (Std Bundle, Tools, Extensions and the
application). Both inputs are generated projections; this tool only unions
their immutable rows, replaces the accepted product's offers/recommendations,
and writes the next `/data/` pointer+snapshot pair deterministically.
"""
from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path


def read_json(path: Path) -> dict:
    value = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(value, dict):
        raise SystemExit(f"{path}: expected a JSON object")
    return value


def load(directory: Path) -> tuple[dict, dict]:
    pointer = read_json(directory / "current.json")
    name = pointer.get("sha256")
    if not isinstance(name, str) or len(name) != 64:
        raise SystemExit(f"{directory}: invalid pointer sha256")
    snapshot = read_json(directory / "snapshots" / f"{name}.json")
    return pointer, snapshot


def merge(accepted: dict, previous: dict) -> dict:
    accepted_products = {offer["product"] for offer in accepted.get("offers", [])}
    # Keep only current public GitHub rows from the previous snapshot. Legacy
    # internal-feed rows use old repository identities that the website parser
    # must not consume.
    releases = {row["release_id"]: row for row in previous.get("releases", [])
                if str(row.get("release_url", "")).startswith("https://github.com/")}
    releases.update({row["release_id"]: row for row in accepted.get("releases", [])})
    asset_ids = {asset["asset_id"] for row in releases.values()
                 for asset in row.get("assets", [])}
    offers = [offer for offer in previous.get("offers", [])
              if offer.get("product") not in accepted_products
              and all(asset in asset_ids for asset in offer.get("primary_asset_ids", []))]
    offers += accepted.get("offers", [])
    offer_ids = {offer["offer_id"] for offer in offers}
    recommendations = [item for item in previous.get("recommendations", [])
                       if item.get("product") not in accepted_products
                       and item.get("offer_id") in offer_ids]
    recommendations += accepted.get("recommendations", [])
    components = {row["id"]: row for row in previous.get("components", [])}
    components.update({row["id"]: row for row in accepted.get("components", [])})
    withdrawals = {row.get("release_id", repr(row)): row
                   for row in previous.get("withdrawals", [])}
    withdrawals.update({row.get("release_id", repr(row)): row
                        for row in accepted.get("withdrawals", [])})
    return {
        "schema_version": accepted["schema_version"],
        "snapshot_revision": None,
        "root_source_sha": accepted["root_source_sha"],
        "generated_at": accepted["generated_at"],
        "source_evidence_refs": sorted(set(previous.get("source_evidence_refs", []))
                                        | set(accepted.get("source_evidence_refs", []))),
        "components": sorted(components.values(), key=lambda row: row["id"]),
        "releases": sorted(releases.values(), key=lambda row: row["release_id"]),
        "offers": sorted(offers, key=lambda row: row["offer_id"]),
        "recommendations": sorted(recommendations,
                                  key=lambda row: (row["product"], row["target"],
                                                   row["channel"], row["offer_id"])),
        "withdrawals": sorted(withdrawals.values(), key=lambda row: repr(row)),
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--accepted", type=Path, required=True)
    parser.add_argument("--previous", type=Path, required=True)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--verified-at", required=True)
    parser.add_argument("--revision", type=int, default=0)
    parser.add_argument("--facts", type=Path,
                        help="verified public release facts to append as pending rows")
    args = parser.parse_args()
    accepted_pointer, accepted = load(args.accepted)
    previous_pointer, previous = load(args.previous)
    if accepted_pointer.get("revision") != previous_pointer.get("revision"):
        # Revision is caller-controlled; the accepted projection is the base.
        pass
    snapshot = merge(accepted, previous)
    if args.facts:
        facts = read_json(args.facts)
        components = {row["id"] for row in snapshot["components"]}
        releases = {row["release_id"]: row for row in snapshot["releases"]}
        for entry in facts.get("results", []):
            component = entry.get("component")
            if component not in components:
                continue
            version = entry.get("version")
            if not isinstance(version, str):
                continue
            rid = f"{component}-{version}"
            if rid in releases:
                continue
            assets = []
            for asset in entry.get("assets", []):
                name = asset.get("name", "")
                kind = ("archive" if name.endswith((".tar.gz", ".zip", ".tgz"))
                        else "checksum" if name.endswith(".sha256")
                        else "evidence")
                target = asset.get("target", "any")
                if (component == "std" or component.startswith("std-")) and target == "any":
                    target = "source"
                assets.append({
                    "asset_id": f"{rid}-{name}",
                    "name": name,
                    "size": asset.get("size", 0),
                    "sha256": asset.get("sha256"),
                    "target": target,
                    "kind": kind,
                    "download_url": asset.get("download_url") or (
                        f"https://github.com/{entry['repository']}/releases/download/"
                        f"{entry['tag']}/{name}"),
                    "platform_status": "not-applicable" if target in ("any", "source") else "supported",
                    "runtime_requirements": [],
                    "signature_state": "unsigned",
                })
            releases[rid] = {
                "release_id": rid,
                "component_id": component,
                "version": version,
                "tag": entry["tag"],
                "channel": version.split("-", 1)[1].split(".", 1)[0] if "-" in version else "stable",
                "source_sha": entry["source_sha"],
                "published_at": entry.get("published_at"),
                "release_url": f"https://github.com/{entry['repository']}/releases/tag/{entry['tag']}",
                "evidence_url": entry.get("evidence_url"),
                "evidence_sha256": entry["index_sha256"],
                "distribution_state": "available",
                "integration_state": "pending",
                "assets": assets,
            }
        snapshot["releases"] = sorted(releases.values(), key=lambda row: row["release_id"])
    for row in snapshot["releases"]:
        urls = f"{row.get('release_url', '')} {row.get('evidence_url', '')} " + " ".join(
            str(asset.get("download_url", "")) for asset in row.get("assets", []))
        if "git.cflmy.cn" in urls:
            raise SystemExit(f"{row['release_id']}: internal Gitea release URL is not a public source")
    snapshot["snapshot_revision"] = args.revision
    text = (json.dumps(snapshot, ensure_ascii=False, indent=2, sort_keys=True)
            + "\n").encode("utf-8")
    digest = hashlib.sha256(text).hexdigest()
    args.out.mkdir(parents=True, exist_ok=True)
    (args.out / "snapshots").mkdir(exist_ok=True)
    (args.out / "snapshots" / f"{digest}.json").write_bytes(text)
    pointer = {
        "schema_version": 1,
        "revision": args.revision,
        "snapshot": f"/data/snapshots/{digest}.json",
        "sha256": digest,
        "verified_at": args.verified_at,
    }
    (args.out / "current.json").write_text(
        json.dumps(pointer, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({"snapshot": digest, "revision": args.revision,
                      "offers": len(snapshot["offers"]),
                      "releases": len(snapshot["releases"])}, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
