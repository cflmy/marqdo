#!/usr/bin/env python3
"""Mirror one accepted GitHub Release byte-for-byte to Gitee.

GitHub remains the original release channel; Gitee receives the *same tag* and
the *same asset bytes*.  This tool never builds, signs, recompresses or retags,
never overwrites a differing asset, and re-reads every attachment anonymously
after upload.  Partial failures stay visible (the caller records the mirror as
pending/failed and retries only the missing bytes).

Environment: MARQDO_GITEE_TOKEN (required unless --dry-run), MARQDO_GITEE_USERNAME.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import subprocess
import sys
import tempfile
import urllib.error
import urllib.parse
import urllib.request
import uuid
from pathlib import Path

GITHUB_API = "https://api.github.com"
GITEE_API = "https://gitee.com/api/v5"
GITEE_DOWNLOAD = "https://gitee.com"
CHUNK = 1024 * 1024
MAX_BYTES = 2 * 1024 * 1024 * 1024
GITEE_MAX_ATTACHMENT_BYTES = 100 * 1024 * 1024  # Gitee per-file attachment ceiling (100 MiB)


class MirrorError(Exception):
    pass


def sha256_hex(value: str) -> str:
    value = value.strip().lower().removeprefix("sha256:")
    if len(value) != 64 or any(ch not in "0123456789abcdef" for ch in value):
        raise MirrorError(f"invalid sha256 digest: {value!r}")
    return value


def github_headers() -> dict[str, str]:
    headers = {"Accept": "application/vnd.github+json", "User-Agent": "marqdo-mirror/1"}
    token = os.environ.get("MARQDO_GITHUB_TOKEN")
    if token:
        headers["Authorization"] = f"Bearer {token}"
    return headers


def http_json(url: str, method: str = "GET", data: bytes | None = None,
              headers: dict | None = None) -> dict:
    request = urllib.request.Request(url, method=method, data=data,
                                     headers=headers or {"User-Agent": "marqdo-mirror/1"})
    try:
        with urllib.request.urlopen(request, timeout=120) as response:
            return json.loads(response.read().decode() or "{}")
    except urllib.error.HTTPError as error:
        target = urllib.parse.urlsplit(url)
        body = "" if target.query else error.read().decode(errors="replace")[:400]
        raise MirrorError(f"HTTP {error.code} {method} {target.netloc}{target.path}: {body}") from None


def download(url: str) -> tuple[bytes, str]:
    request = urllib.request.Request(url, headers={"User-Agent": "marqdo-mirror/1"})
    digest = hashlib.sha256()
    chunks = []
    total = 0
    with urllib.request.urlopen(request, timeout=300) as response:
        while True:
            chunk = response.read(CHUNK)
            if not chunk:
                break
            total += len(chunk)
            if total > MAX_BYTES:
                raise MirrorError(f"asset exceeds {MAX_BYTES} bytes: {url}")
            chunks.append(chunk)
            digest.update(chunk)
    return b"".join(chunks), "sha256:" + digest.hexdigest()


def evidence_assets(path: Path | None) -> dict[str, dict]:
    if path is None:
        return {}
    data = json.loads(path.read_text(encoding="utf-8"))
    assets = data.get("assets") if isinstance(data, dict) else None
    if not isinstance(assets, list):
        raise MirrorError("evidence file has no assets list")
    result = {}
    for asset in assets:
        name = asset.get("name")
        if not isinstance(name, str) or not name:
            raise MirrorError(f"evidence asset without name: {asset!r}")
        size = asset.get("size")
        digest = asset.get("sha256")
        result[name] = {
            "size": int(size) if size is not None else None,
            "sha256": sha256_hex(digest) if digest else None,
        }
    return result


def plan_actions(github_assets: list[dict], gitee_assets: list[dict],
                 evidence: dict[str, dict],
                 max_asset_bytes: int | None = None) -> list[dict]:
    """Decide per asset: upload, skip (identical), skip-size-limit, or conflict (never overwrite)."""
    gitee_by_name = {asset.get("name"): asset for asset in gitee_assets}
    actions = []
    for asset in github_assets:
        name = asset.get("name")
        if not name:
            raise MirrorError(f"GitHub asset without name: {asset!r}")
        expected = evidence.get(name, {})
        expected_size = expected.get("size") or asset.get("size")
        existing = gitee_by_name.get(name)
        if existing is not None:
            existing_size = existing.get("size")
            if expected_size is not None and existing_size is not None \
                    and int(existing_size) != int(expected_size):
                actions.append({"name": name, "action": "conflict",
                                "reason": "same name with different size on Gitee"})
                continue
            if expected.get("sha256"):
                actions.append({"name": name, "action": "verify-existing",
                                "reason": "re-read the existing Gitee asset"})
                continue
            actions.append({"name": name, "action": "skip",
                            "reason": "same name and size; digest unavailable"})
            continue
        if max_asset_bytes is not None and expected_size is not None and int(expected_size) > max_asset_bytes:
            actions.append({"name": name, "action": "skip-size-limit",
                            "size": int(expected_size),
                            "reason": f"exceeds Gitee {max_asset_bytes}-byte attachment ceiling (mirrored via S3)"})
            continue
        actions.append({"name": name, "action": "upload", "reason": "missing on Gitee"})
    return actions


def gitee_token() -> str:
    token = os.environ.get("MARQDO_GITEE_TOKEN")
    if not token:
        raise MirrorError("MARQDO_GITEE_TOKEN is required")
    return token


def gitee_owner() -> str:
    return os.environ.get("MARQDO_GITEE_USERNAME", "cflmy")


def gitee_release(repo: str, tag: str) -> dict | None:
    url = f"{GITEE_API}/repos/{gitee_owner()}/{urllib.parse.quote(repo)}/releases/tags/{urllib.parse.quote(tag)}"
    url += f"?access_token={gitee_token()}"
    try:
        return http_json(url)
    except MirrorError as error:
        if "HTTP 404" in str(error):
            return None
        raise


def create_gitee_release(repo: str, tag: str, name: str, body: str,
                         source_sha: str, prerelease: bool) -> dict:
    query = urllib.parse.urlencode({"access_token": gitee_token()})
    payload = json.dumps({
        "tag_name": tag,
        "name": name,
        "body": body,
        "target_commitish": source_sha,
        "prerelease": prerelease,
    }).encode()
    return http_json(f"{GITEE_API}/repos/{gitee_owner()}/{repo}/releases?{query}",
                     method="POST", data=payload,
                     headers={"Content-Type": "application/json",
                              "User-Agent": "marqdo-mirror/1"})


def upload_attachment(repo: str, release_id: int, name: str, data: bytes) -> dict:
    boundary = "----marqdo" + uuid.uuid4().hex
    parts = []
    parts.append(f"--{boundary}\r\n".encode())
    parts.append(
        f'Content-Disposition: form-data; name="file"; filename="{name}"\r\n'.encode())
    parts.append(b"Content-Type: application/octet-stream\r\n\r\n")
    parts.append(data)
    parts.append(f"\r\n--{boundary}--\r\n".encode())
    body = b"".join(parts)
    query = urllib.parse.urlencode({"access_token": gitee_token()})
    url = (f"{GITEE_API}/repos/{gitee_owner()}/{repo}/releases/{release_id}"
           f"/attach_files?{query}")
    request = urllib.request.Request(
        url, method="POST", data=body,
        headers={"Content-Type": f"multipart/form-data; boundary={boundary}",
                 "User-Agent": "marqdo-mirror/1"})
    with urllib.request.urlopen(request, timeout=600) as response:
        return json.loads(response.read().decode() or "{}")


def anonymous_gitee_digest(repo: str, tag: str, name: str) -> tuple[int, str]:
    url = (f"{GITEE_DOWNLOAD}/{gitee_owner()}/{repo}/releases/download/"
           f"{urllib.parse.quote(tag)}/{urllib.parse.quote(name)}")
    data, digest = download(url)
    return len(data), digest


def sync_tag(repo: str, gitee_repo: str, tag: str) -> str:
    authority = gitee_owner()
    github = f"https://github.com/{authority}/{repo}.git"
    proxy = os.environ.get("MARQDO_GITHUB_GIT_PROXY", "").rstrip("/")
    if proxy:
        # Environments without direct github.com git access (marqdo#119 M3).
        github = f"{proxy}/{github}"
    gitee = f"https://gitee.com/{authority}/{gitee_repo}.git"
    ref = f"refs/tags/{tag}"
    env = dict(os.environ, GIT_TERMINAL_PROMPT="0", GIT_CONFIG_COUNT="2",
               GIT_CONFIG_KEY_0="credential.https://gitee.com.helper", GIT_CONFIG_VALUE_0="",
               GIT_CONFIG_KEY_1="credential.https://gitee.com.helper",
               GIT_CONFIG_VALUE_1=("!f() { if [ \"$1\" = get ]; then "
                                   "printf 'username=%s\\npassword=%s\\n' "
                                   '"$MARQDO_GITEE_USERNAME" "$MARQDO_GITEE_TOKEN"; fi; }; f'))
    env["MARQDO_GITEE_USERNAME"] = authority
    env["MARQDO_GITEE_TOKEN"] = gitee_token()
    with tempfile.TemporaryDirectory(prefix="marqdo-mirror-tag-") as folder:
        def git(*args: str) -> str:
            result = subprocess.run(["git", *args], cwd=folder, env=env,
                                    capture_output=True, text=True, timeout=180)
            if result.returncode:
                raise MirrorError(f"git {args[0]} failed: {result.stderr.strip()}")
            return result.stdout.strip()

        git("check-ref-format", ref)
        git("init", "--quiet")
        # Gitee rejects a shallow update, so the mirrored tag keeps its full
        # ancestry. The public source repositories are small snapshots.
        git("fetch", "--quiet", github, f"{ref}:{ref}")
        object_sha = git("rev-parse", ref)
        source_sha = git("rev-parse", f"{ref}^{{commit}}")
        expected = f"{object_sha}\t{ref}"
        existing = git("ls-remote", "--refs", gitee, ref)
        if existing and existing != expected:
            raise MirrorError(f"Gitee tag {tag} already refers to a different Git object")
        if not existing:
            git("push", "--quiet", gitee, f"{ref}:{ref}")
        if git("ls-remote", "--refs", gitee, ref) != expected:
            raise MirrorError(f"Gitee tag {tag} did not read back as {object_sha}")
        return source_sha


def mirror(repo: str, gitee_repo: str, tag: str, evidence_path: Path | None,
           dry_run: bool, max_asset_bytes: int | None = GITEE_MAX_ATTACHMENT_BYTES) -> dict:
    release = http_json(
        f"{GITHUB_API}/repos/{gitee_owner()}/{repo}/releases/tags/{urllib.parse.quote(tag)}",
        headers=github_headers())
    github_assets = release.get("assets") or []
    if not github_assets:
        raise MirrorError(f"GitHub release {repo}@{tag} has no assets")
    evidence = evidence_assets(evidence_path)
    for asset in github_assets:
        expected = evidence.get(asset.get("name"), {})
        if expected.get("size") is not None and int(expected["size"]) != int(asset.get("size", -1)):
            raise MirrorError(f"{repo}@{tag}/{asset['name']}: GitHub size does not match evidence")
    existing = gitee_release(gitee_repo, tag)
    existing_assets = (existing or {}).get("assets") or []
    actions = plan_actions(github_assets, existing_assets, evidence, max_asset_bytes=max_asset_bytes)
    report = {"repo": repo, "gitee_repo": gitee_repo, "tag": tag,
              "actions": actions, "dry_run": dry_run, "status": "pending",
              "mirrored": [], "skipped_size_limit": [], "conflicts": []}
    for action in actions:
        if action["action"] == "conflict":
            report["conflicts"].append(action["name"])
    if report["conflicts"]:
        report["status"] = "conflict"
        if not dry_run:
            raise MirrorError(f"conflicting Gitee assets: {report['conflicts']}")
        return report
    if dry_run:
        return report
    report["source_sha"] = sync_tag(repo, gitee_repo, tag)
    if existing is None:
        existing = create_gitee_release(gitee_repo, tag,
                                        release.get("name") or tag,
                                        release.get("body") or "",
                                        report["source_sha"], bool(release.get("prerelease")))
    release_id = existing.get("id")
    if not release_id:
        raise MirrorError(f"cannot resolve Gitee release id for {gitee_repo}@{tag}")
    for action in actions:
        name = action["name"]
        if action["action"] == "skip-size-limit":
            report["skipped_size_limit"].append({
                "name": name,
                "size": action.get("size"),
                "reason": action["reason"],
            })
            continue
        github_asset = next(asset for asset in github_assets if asset.get("name") == name)
        expected = evidence.get(name, {})
        data, local_digest = download(github_asset["browser_download_url"])
        if expected.get("size") is not None and len(data) != expected["size"]:
            raise MirrorError(f"{repo}@{tag}/{name}: GitHub size does not match evidence")
        if expected.get("sha256") and sha256_hex(expected["sha256"]) != \
                local_digest.removeprefix("sha256:"):
            raise MirrorError(f"{repo}@{tag}/{name}: GitHub bytes do not match evidence")
        if action["action"] in {"skip", "verify-existing"}:
            size, digest = anonymous_gitee_digest(gitee_repo, tag, name)
            if size != len(data):
                raise MirrorError(f"{gitee_repo}@{tag}/{name}: existing Gitee size differs")
            if digest != local_digest:
                raise MirrorError(f"{gitee_repo}@{tag}/{name}: existing Gitee digest differs")
            report["mirrored"].append({"name": name, "status": "existing-verified",
                                       "sha256": digest})
            continue
        upload_attachment(gitee_repo, release_id, name, data)
        size, digest = anonymous_gitee_digest(gitee_repo, tag, name)
        if size != len(data) or digest != local_digest:
            raise MirrorError(f"{gitee_repo}@{tag}/{name}: anonymous read-back mismatch")
        report["mirrored"].append({"name": name, "status": "uploaded", "sha256": digest})
    report["status"] = "mirrored"
    return report


def main(argv: list[str]) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--repo", required=True, help="GitHub repository name")
    parser.add_argument("--gitee-repo", required=True, help="Gitee repository name")
    parser.add_argument("--tag", required=True)
    parser.add_argument("--evidence", default=None)
    parser.add_argument("--out", default=None)
    parser.add_argument("--max-asset-bytes", type=int, default=GITEE_MAX_ATTACHMENT_BYTES,
                        help="Skip attachments exceeding this byte limit (0 disables)")
    parser.add_argument("--dry-run", action="store_true")
    args = parser.parse_args(argv)
    evidence = Path(args.evidence) if args.evidence else None
    max_bytes = args.max_asset_bytes if args.max_asset_bytes > 0 else None
    try:
        report = mirror(args.repo, args.gitee_repo, args.tag, evidence, args.dry_run, max_asset_bytes=max_bytes)
    except (MirrorError, OSError, ValueError) as error:
        print(f"mirror-gitee: FAIL: {error}", file=sys.stderr)
        return 1
    text = json.dumps(report, ensure_ascii=False, indent=2, sort_keys=True) + "\n"
    if args.out:
        Path(args.out).write_text(text, encoding="utf-8")
    print(text, end="")
    return 0 if report["status"] in {"mirrored", "pending"} else 1


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
