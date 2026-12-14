#!/usr/bin/env python3
"""Merge a current accepted snapshot with a previous public snapshot.

The accepted snapshot carries the newly accepted product scope (for example the
three CLI platforms). The previous snapshot carries verified rows for components
that are not re-accepted in this round (Std Bundle, Tools, Extensions and the
application). Both inputs are generated projections; this tool only unions
their immutable rows, replaces recommendations for the accepted channel/platform,
and writes the next `/data/` pointer+snapshot pair deterministically.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import re
import sys
from pathlib import Path


def read_json(path: Path) -> dict:
    value = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(value, dict):
        raise SystemExit(f"{path}: expected a JSON object")
    return value


def load(directory: Path) -> tuple[dict, dict]:
    pointer = read_json(directory / "current.json")
    name = pointer.get("sha256")
    if (not isinstance(name, str) or not re.fullmatch(r"[a-f0-9]{64}", name)
            or pointer.get("snapshot") != f"/data/snapshots/{name}.json"):
        raise SystemExit(f"{directory}: invalid snapshot identity in current.json")
    path = directory / "snapshots" / f"{name}.json"
    body = path.read_bytes()
    if hashlib.sha256(body).hexdigest() != name:
        raise SystemExit(f"{path}: snapshot bytes do not match current.json sha256")
    snapshot = json.loads(body)
    if (not isinstance(snapshot, dict) or snapshot.get("schema_version") != 1
            or pointer.get("schema_version") != 1 or type(pointer.get("revision")) is not int
            or pointer["revision"] < 0 or snapshot.get("snapshot_revision") != pointer["revision"]):
        raise SystemExit(f"{path}: snapshot revision does not match a valid current.json")
    return pointer, snapshot


def offer_problem(offer: dict, assets_by_release: dict[str, set[str]]) -> str | None:
    dependencies = set()
    for member in offer["components"]:
        release_id = member["release_id"]
        if release_id not in assets_by_release:
            return f"missing release {release_id}"
        for asset_id in member["asset_ids"]:
            if asset_id not in assets_by_release[release_id]:
                return f"asset {asset_id} is absent from dependency {release_id}"
            dependencies.add(asset_id)
    for asset_id in offer["primary_asset_ids"]:
        if asset_id not in dependencies:
            return f"primary asset {asset_id} is absent from the offer dependencies"
    return None


def merge(accepted: dict, previous: dict) -> dict:
    known_offers = {offer["offer_id"] for offer in accepted.get("offers", [])}
    def recommendation_key(row: dict) -> tuple[str, str, str]:
        return row["product"], row["channel"], row["target"]

    accepted_slots = {recommendation_key(row) for row in accepted.get("recommendations", [])}
    # Keep only current public GitHub rows from the previous snapshot. Legacy
    # internal-feed rows use old repository identities that the website parser
    # must not consume.
    releases = {row["release_id"]: row for row in previous.get("releases", [])
                if str(row.get("release_url", "")).startswith("https://github.com/")}
    releases.update({row["release_id"]: row for row in accepted.get("releases", [])})
    assets_by_release = {rid: {asset["asset_id"] for asset in row["assets"]}
                         for rid, row in releases.items()}
    offers = []
    for offer in accepted.get("offers", []):
        if problem := offer_problem(offer, assets_by_release):
            raise SystemExit(f"Accepted offer {offer['offer_id']}: {problem}. "
                             "Regenerate the accepted projection from its release evidence.")
        offers.append(offer)
    for offer in previous.get("offers", []):
        if offer["offer_id"] in known_offers:
            continue
        if problem := offer_problem(offer, assets_by_release):
            print(f"Skipping previous offer {offer['offer_id']}: {problem}", file=sys.stderr)
            continue
        offers.append(offer)
    offer_ids = {offer["offer_id"] for offer in offers}
    recommendations = [item for item in previous.get("recommendations", [])
                       if recommendation_key(item) not in accepted_slots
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
    _, accepted = load(args.accepted)
    _, previous = load(args.previous)
    snapshot = merge(accepted, previous)
    if args.facts:
        facts = read_json(args.facts)
        components = {row["id"] for row in snapshot["components"]}
        releases = {row["release_id"]: row for row in snapshot["releases"]}
        retained_releases = {
            member["release_id"]
            for offer in snapshot["offers"]
            for member in offer["components"]
        }
        for entry in facts.get("results", []):
            component = entry.get("component")
            if component not in components:
                continue
            version = entry.get("version")
            if not isinstance(version, str):
                continue
            rid = f"{component}-{version}"
            # A verified independent release may refresh discovery metadata.
            # Accepted or offered releases carry the exact dependency assets
            # of the acceptance projection, including evidence attachments.
            if rid in retained_releases or releases.get(rid, {}).get("integration_state") == "accepted":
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
