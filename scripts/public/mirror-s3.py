#!/usr/bin/env python3
"""Mirror one accepted GitHub Release (or local artifact dir) byte-for-byte to S3.

GitHub remains the original release channel; S3 receives the exact same bytes
under an immutable prefix (default ``releases/mqdh/<tag>`` for ``marqdo-app``).
Every existing or uploaded object is verified via an anonymous public HTTPS
read-back checking exact byte size and SHA-256.  Differing bytes on an existing
immutable key fail closed instead of overwriting.

Environment (never logged or persisted):
  MARQDO_S3_ENDPOINT    S3 host or https:// URL (e.g. s3.cflmy.cn)
  MARQDO_S3_BUCKET      Bucket name (e.g. marqdo)
  MARQDO_S3_ACCESS_KEY  S3 access key (required unless --dry-run)
  MARQDO_S3_SECRET_KEY  S3 secret key (required unless --dry-run)
  MARQDO_S3_REGION      Optional signing region (default: us-east-1)
  MARQDO_GITHUB_TOKEN   Optional GitHub token for release API reads
"""
from __future__ import annotations

import argparse
import datetime as dt
import hashlib
import hmac
import json
import mimetypes
import os
import re
import sys
import tempfile
import time
import urllib.error
import urllib.parse
import urllib.request
import xml.etree.ElementTree as ET
from pathlib import Path

GITHUB_API = "https://api.github.com"
USER_AGENT = "marqdo-s3-mirror/1"
CHUNK_BYTES = 4 * 1024 * 1024
MULTIPART_THRESHOLD = 32 * 1024 * 1024
PART_SIZE = 16 * 1024 * 1024
MAX_BYTES = 4 * 1024 * 1024 * 1024
TAG_RE = re.compile(r"^[0-9A-Za-z._-]+$")
REPO_RE = re.compile(r"^[a-z0-9][a-z0-9-]*$")
KEY_SAFE_RE = re.compile(r"^[0-9A-Za-z._/@+-]+$")


class MirrorS3Error(Exception):
    pass


def sha256_hex(value: str) -> str:
    cleaned = value.strip().lower().removeprefix("sha256:")
    if len(cleaned) != 64 or any(ch not in "0123456789abcdef" for ch in cleaned):
        raise MirrorS3Error(f"invalid sha256 digest: {value!r}")
    return cleaned


def sha256_file(path: Path) -> tuple[int, str]:
    digest = hashlib.sha256()
    total = 0
    with path.open("rb") as handle:
        while True:
            chunk = handle.read(CHUNK_BYTES)
            if not chunk:
                break
            total += len(chunk)
            digest.update(chunk)
    return total, digest.hexdigest()


def normalize_endpoint(raw: str) -> tuple[str, str]:
    """Return (base_url_without_trailing_slash, host_header)."""
    value = raw.strip()
    if not value:
        raise MirrorS3Error("MARQDO_S3_ENDPOINT is required")
    if "://" not in value:
        value = f"https://{value}"
    parsed = urllib.parse.urlsplit(value)
    if parsed.scheme not in {"https", "http"} or not parsed.netloc:
        raise MirrorS3Error(f"invalid S3 endpoint: {raw!r}")
    if parsed.username or parsed.password:
        raise MirrorS3Error("S3 endpoint must not contain embedded credentials")
    if parsed.path not in {"", "/"} or parsed.query or parsed.fragment:
        raise MirrorS3Error("S3 endpoint must be an origin without path or query")
    return f"{parsed.scheme}://{parsed.netloc}", parsed.netloc


def default_prefix(repo: str, tag: str) -> str:
    if repo == "marqdo-app":
        return f"releases/mqdh/{tag}"
    return f"releases/{repo}/{tag}"


def validate_key_part(value: str, label: str) -> str:
    cleaned = value.strip("/")
    if not cleaned or ".." in cleaned.split("/") or not KEY_SAFE_RE.fullmatch(cleaned):
        raise MirrorS3Error(f"invalid {label}: {value!r}")
    return cleaned


def _hmac_sha256(key: bytes, message: str) -> bytes:
    return hmac.new(key, message.encode("utf-8"), hashlib.sha256).digest()


def _sigv4_signing_key(secret_key: str, date_stamp: str, region: str, service: str = "s3") -> bytes:
    k_date = _hmac_sha256(("AWS4" + secret_key).encode("utf-8"), date_stamp)
    k_region = _hmac_sha256(k_date, region)
    k_service = _hmac_sha256(k_region, service)
    return _hmac_sha256(k_service, "aws4_request")


def _encode_uri_path(path: str) -> str:
    return "/".join(urllib.parse.quote(seg, safe="-_.~") for seg in path.split("/"))


def _canonical_query(query: str) -> str:
    if not query:
        return ""
    pairs = urllib.parse.parse_qsl(query, keep_blank_values=True)
    pairs.sort(key=lambda item: (item[0], item[1]))
    return "&".join(
        f"{urllib.parse.quote(k, safe='-_.~')}={urllib.parse.quote(v, safe='-_.~')}"
        for k, v in pairs
    )


def sign_s3_request(
    *,
    method: str,
    url: str,
    host: str,
    access_key: str,
    secret_key: str,
    region: str,
    payload_sha256: str,
    extra_headers: dict[str, str] | None = None,
    now: dt.datetime | None = None,
) -> dict[str, str]:
    """Compute AWS Signature Version 4 headers for an S3 HTTP request."""
    parsed = urllib.parse.urlsplit(url)
    timestamp = (now or dt.datetime.now(dt.timezone.utc)).astimezone(dt.timezone.utc)
    amz_date = timestamp.strftime("%Y%m%dT%H%M%SZ")
    date_stamp = timestamp.strftime("%Y%m%d")

    headers_lower: dict[str, str] = {
        "host": host,
        "x-amz-content-sha256": payload_sha256,
        "x-amz-date": amz_date,
    }
    if extra_headers:
        for k, v in extra_headers.items():
            headers_lower[k.lower()] = " ".join(v.strip().split())

    signed_keys = sorted(headers_lower.keys())
    canonical_headers = "".join(f"{k}:{headers_lower[k]}\n" for k in signed_keys)
    signed_headers = ";".join(signed_keys)
    canonical_uri = _encode_uri_path(parsed.path or "/")
    canonical_query = _canonical_query(parsed.query)
    canonical_request = "\n".join([
        method.upper(),
        canonical_uri,
        canonical_query,
        canonical_headers,
        signed_headers,
        payload_sha256,
    ])
    scope = f"{date_stamp}/{region}/s3/aws4_request"
    string_to_sign = "\n".join([
        "AWS4-HMAC-SHA256",
        amz_date,
        scope,
        hashlib.sha256(canonical_request.encode("utf-8")).hexdigest(),
    ])
    signing_key = _sigv4_signing_key(secret_key, date_stamp, region, "s3")
    signature = hmac.new(signing_key, string_to_sign.encode("utf-8"), hashlib.sha256).hexdigest()

    out = {"User-Agent": USER_AGENT}
    if extra_headers:
        out.update(extra_headers)
    out["x-amz-content-sha256"] = payload_sha256
    out["x-amz-date"] = amz_date
    out["Authorization"] = (
        f"AWS4-HMAC-SHA256 Credential={access_key}/{scope}, "
        f"SignedHeaders={signed_headers}, Signature={signature}"
    )
    return out


class S3Client:
    """Minimal path-style S3 client with SigV4 auth and anonymous read-back."""

    def __init__(
        self,
        endpoint: str,
        bucket: str,
        access_key: str,
        secret_key: str,
        region: str = "us-east-1",
    ) -> None:
        self.base_url, self.host = normalize_endpoint(endpoint)
        self.bucket = validate_key_part(bucket, "S3 bucket")
        self.access_key = access_key
        self.secret_key = secret_key
        self.region = region or "us-east-1"

    def public_url(self, key: str) -> str:
        clean_key = validate_key_part(key, "S3 object key")
        encoded = "/".join(urllib.parse.quote(seg, safe="-_.~") for seg in clean_key.split("/"))
        return f"{self.base_url}/{urllib.parse.quote(self.bucket, safe='-_.~')}/{encoded}"

    def _signed_request(
        self,
        method: str,
        url: str,
        body: bytes = b"",
        extra_headers: dict[str, str] | None = None,
        timeout: int = 300,
    ) -> tuple[int, dict[str, str], bytes]:
        payload_sha256 = hashlib.sha256(body).hexdigest()
        headers = sign_s3_request(
            method=method,
            url=url,
            host=self.host,
            access_key=self.access_key,
            secret_key=self.secret_key,
            region=self.region,
            payload_sha256=payload_sha256,
            extra_headers=extra_headers,
        )
        req = urllib.request.Request(url, data=body if method in {"PUT", "POST"} else None,
                                     method=method, headers=headers)
        try:
            with urllib.request.urlopen(req, timeout=timeout) as resp:
                resp_headers = {k.lower(): v for k, v in resp.headers.items()}
                return resp.status, resp_headers, resp.read()
        except urllib.error.HTTPError as err:
            detail = err.read().decode("utf-8", errors="replace")[:400]
            raise MirrorS3Error(f"S3 {method} {urllib.parse.urlsplit(url).path} failed: HTTP {err.code} {detail}") from None

    def head_public(self, key: str) -> int | None:
        url = self.public_url(key)
        req = urllib.request.Request(url, method="HEAD", headers={"User-Agent": USER_AGENT})
        try:
            with urllib.request.urlopen(req, timeout=30) as resp:
                length = resp.headers.get("Content-Length")
                return int(length) if length and length.isdigit() else -1
        except urllib.error.HTTPError as err:
            if err.code in {404, 403}:
                return None
            raise MirrorS3Error(f"S3 HEAD {url} failed: HTTP {err.code}") from None

    def readback_public(self, key: str, expected_size: int | None = None) -> tuple[int, str]:
        """Anonymously read back an object over HTTPS and return (bytes, sha256)."""
        url = self.public_url(key)
        last_err: Exception | None = None
        for attempt in range(4):
            if attempt:
                time.sleep(2 * attempt)
            try:
                req = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
                digest = hashlib.sha256()
                total = 0
                with urllib.request.urlopen(req, timeout=600) as resp:
                    while True:
                        chunk = resp.read(CHUNK_BYTES)
                        if not chunk:
                            break
                        total += len(chunk)
                        if total > MAX_BYTES:
                            raise MirrorS3Error(f"anonymous read-back exceeded limit: {url}")
                        digest.update(chunk)
                if expected_size is not None and total != expected_size:
                    raise MirrorS3Error(
                        f"anonymous read-back size mismatch for {key}: expected {expected_size}, got {total}"
                    )
                return total, digest.hexdigest()
            except (urllib.error.URLError, OSError) as err:
                last_err = err
        raise MirrorS3Error(f"anonymous read-back failed for {url}: {last_err}")

    def put_bytes(self, key: str, data: bytes, content_type: str = "application/octet-stream") -> None:
        url = self.public_url(key)
        self._signed_request("PUT", url, body=data, extra_headers={"Content-Type": content_type})

    def put_file(self, key: str, path: Path) -> None:
        size = path.stat().st_size
        content_type = mimetypes.guess_type(path.name)[0] or "application/octet-stream"
        if size <= MULTIPART_THRESHOLD:
            self.put_bytes(key, path.read_bytes(), content_type=content_type)
            return
        self._multipart_upload(key, path, content_type)

    def _multipart_upload(self, key: str, path: Path, content_type: str) -> None:
        base_url = self.public_url(key)
        _, _, init_body = self._signed_request(
            "POST",
            f"{base_url}?uploads=",
            body=b"",
            extra_headers={"Content-Type": content_type},
        )
        root = ET.fromstring(init_body)
        upload_id = None
        for elem in root.iter():
            if elem.tag.endswith("UploadId") and elem.text:
                upload_id = elem.text.strip()
                break
        if not upload_id:
            raise MirrorS3Error(f"S3 CreateMultipartUpload returned no UploadId for {key}")

        parts: list[tuple[int, str]] = []
        try:
            with path.open("rb") as handle:
                part_number = 1
                while True:
                    chunk = handle.read(PART_SIZE)
                    if not chunk:
                        break
                    part_url = f"{base_url}?partNumber={part_number}&uploadId={urllib.parse.quote(upload_id, safe='')}"
                    last_err: Exception | None = None
                    etag: str | None = None
                    for attempt in range(4):
                        if attempt:
                            time.sleep(2 * attempt)
                        try:
                            _, resp_headers, _ = self._signed_request("PUT", part_url, body=chunk, timeout=600)
                            etag = resp_headers.get("etag")
                            if not etag:
                                raise MirrorS3Error(f"missing ETag for part {part_number} of {key}")
                            break
                        except (MirrorS3Error, urllib.error.URLError, OSError) as err:
                            last_err = err
                    if etag is None:
                        raise MirrorS3Error(f"upload part {part_number} failed for {key}: {last_err}")
                    parts.append((part_number, etag))
                    part_number += 1

            xml_parts = [
                "<CompleteMultipartUpload>",
                *(
                    f"<Part><PartNumber>{num}</PartNumber><ETag>{etag}</ETag></Part>"
                    for num, etag in parts
                ),
                "</CompleteMultipartUpload>",
            ]
            complete_body = "".join(xml_parts).encode("utf-8")
            complete_url = f"{base_url}?uploadId={urllib.parse.quote(upload_id, safe='')}"
            self._signed_request(
                "POST",
                complete_url,
                body=complete_body,
                extra_headers={"Content-Type": "application/xml"},
                timeout=300,
            )
        except Exception:
            try:
                abort_url = f"{base_url}?uploadId={urllib.parse.quote(upload_id, safe='')}"
                self._signed_request("DELETE", abort_url, timeout=60)
            except Exception:
                pass
            raise


def github_headers() -> dict[str, str]:
    headers = {"Accept": "application/vnd.github+json", "User-Agent": USER_AGENT}
    token = os.environ.get("MARQDO_GITHUB_TOKEN")
    if token:
        headers["Authorization"] = f"Bearer {token}"
    return headers


def fetch_github_release(owner: str, repo: str, tag: str) -> dict:
    url = f"{GITHUB_API}/repos/{owner}/{urllib.parse.quote(repo)}/releases/tags/{urllib.parse.quote(tag)}"
    req = urllib.request.Request(url, headers=github_headers())
    try:
        with urllib.request.urlopen(req, timeout=60) as resp:
            return json.loads(resp.read().decode("utf-8"))
    except urllib.error.HTTPError as err:
        raise MirrorS3Error(f"GitHub release lookup failed for {owner}/{repo}@{tag}: HTTP {err.code}") from None


def download_to_file(url: str, dest: Path, expected_size: int | None = None, github_proxy: str = "") -> tuple[int, str]:
    target = f"{github_proxy.rstrip('/')}/{url}" if github_proxy else url
    last_err: Exception | None = None
    for attempt in range(4):
        if attempt:
            time.sleep(3 * attempt)
        try:
            req = urllib.request.Request(target, headers={"User-Agent": USER_AGENT})
            digest = hashlib.sha256()
            total = 0
            with urllib.request.urlopen(req, timeout=600) as resp, dest.open("wb") as out:
                while True:
                    chunk = resp.read(CHUNK_BYTES)
                    if not chunk:
                        break
                    total += len(chunk)
                    if total > MAX_BYTES:
                        raise MirrorS3Error(f"source asset exceeded limit: {url}")
                    out.write(chunk)
                    digest.update(chunk)
            if expected_size is not None and total != expected_size:
                raise MirrorS3Error(f"downloaded size mismatch for {dest.name}: expected {expected_size}, got {total}")
            return total, digest.hexdigest()
        except (urllib.error.URLError, OSError) as err:
            last_err = err
    raise MirrorS3Error(f"download failed for {url}: {last_err}")


def mirror_assets(
    *,
    client: S3Client,
    prefix: str,
    source_release_url: str,
    assets: list[dict],
    dry_run: bool,
    github_proxy: str = "",
    write_manifest: bool = True,
) -> dict:
    """Mirror a list of asset descriptors ({name, path|url, size?, sha256?}) to S3."""
    clean_prefix = validate_key_part(prefix, "S3 prefix")
    results: list[dict] = []
    manifest_assets: list[dict] = []
    checksum_lines: list[str] = []

    with tempfile.TemporaryDirectory(prefix="marqdo-s3-mirror-") as tmp:
        tmp_dir = Path(tmp)
        for asset in assets:
            name = asset["name"]
            if "/" in name or "\\" in name or name in {".", ".."}:
                raise MirrorS3Error(f"invalid asset filename: {name!r}")
            key = f"{clean_prefix}/{name}"
            public_url = client.public_url(key)
            existing_size = None if dry_run else client.head_public(key)

            if dry_run:
                results.append({
                    "name": name,
                    "key": key,
                    "url": public_url,
                    "size": asset.get("size"),
                    "action": "upload",
                })
                continue

            if "path" in asset and asset["path"] is not None:
                local_path = Path(asset["path"])
                size, digest = sha256_file(local_path)
            else:
                local_path = tmp_dir / name
                size, digest = download_to_file(
                    asset["url"],
                    local_path,
                    expected_size=asset.get("size"),
                    github_proxy=github_proxy,
                )

            if asset.get("sha256") and sha256_hex(asset["sha256"]) != digest:
                raise MirrorS3Error(f"source sha256 mismatch for {name}")
            if asset.get("size") is not None and int(asset["size"]) != size:
                raise MirrorS3Error(f"source size mismatch for {name}: expected {asset['size']}, got {size}")

            if existing_size is not None:
                rb_size, rb_digest = client.readback_public(key, expected_size=None)
                if rb_size != size or rb_digest != digest:
                    raise MirrorS3Error(
                        f"immutable S3 conflict for {key}: existing ({rb_size} bytes, {rb_digest}) != source ({size} bytes, {digest})"
                    )
                status = "existing-verified"
            else:
                client.put_file(key, local_path)
                rb_size, rb_digest = client.readback_public(key, expected_size=size)
                if rb_size != size or rb_digest != digest:
                    raise MirrorS3Error(
                        f"anonymous S3 read-back mismatch for {key}: got {rb_size} bytes / {rb_digest}"
                    )
                status = "uploaded-verified"

            if "path" not in asset or asset["path"] is None:
                local_path.unlink(missing_ok=True)

            entry = {
                "name": name,
                "key": key,
                "url": public_url,
                "size": size,
                "sha256": digest,
                "status": status,
            }
            results.append(entry)
            manifest_assets.append({
                "name": name,
                "size": size,
                "sha256": digest,
                "url": public_url,
            })
            checksum_lines.append(f"{digest}  {name}")

    if not dry_run and write_manifest and manifest_assets:
        sha_body = ("\n".join(checksum_lines) + "\n").encode("utf-8")
        sha_key = f"{clean_prefix}/SHA256SUMS"
        client.put_bytes(sha_key, sha_body, content_type="text/plain; charset=utf-8")
        rb_sz, rb_dg = client.readback_public(sha_key, expected_size=len(sha_body))
        if rb_sz != len(sha_body) or rb_dg != hashlib.sha256(sha_body).hexdigest():
            raise MirrorS3Error(f"anonymous read-back mismatch for {sha_key}")

        manifest_obj = {
            "schema": "marqdo.object-storage-mirror",
            "schema_version": 1,
            "endpoint": client.base_url,
            "bucket": client.bucket,
            "prefix": clean_prefix,
            "source_release": source_release_url,
            "verified_at": dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
            "assets": manifest_assets,
        }
        manifest_body = (json.dumps(manifest_obj, ensure_ascii=False, indent=2, sort_keys=True) + "\n").encode("utf-8")
        manifest_key = f"{clean_prefix}/MANIFEST.json"
        client.put_bytes(manifest_key, manifest_body, content_type="application/json")
        rb_sz, rb_dg = client.readback_public(manifest_key, expected_size=len(manifest_body))
        if rb_sz != len(manifest_body) or rb_dg != hashlib.sha256(manifest_body).hexdigest():
            raise MirrorS3Error(f"anonymous read-back mismatch for {manifest_key}")

    return {
        "schema": "marqdo.object-storage-mirror-report",
        "schema_version": 1,
        "endpoint": client.base_url,
        "bucket": client.bucket,
        "prefix": clean_prefix,
        "source_release": source_release_url,
        "dry_run": dry_run,
        "status": "dry-run" if dry_run else "mirrored",
        "assets": results,
    }


def main(argv: list[str]) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--repo", default="marqdo-app", help="GitHub repository name (default: marqdo-app)")
    parser.add_argument("--owner", default="cflmy", help="GitHub owner (default: cflmy)")
    parser.add_argument("--tag", required=True, help="Release tag (e.g. mqdh-v3.1.0-beta.4)")
    parser.add_argument("--prefix", default=None, help="S3 object key prefix (default: releases/mqdh/<tag> for marqdo-app)")
    parser.add_argument("--local-dir", default=None, help="Upload files from a local directory instead of downloading from GitHub")
    parser.add_argument("--min-bytes", type=int, default=0, help="Only mirror assets at least this many bytes")
    parser.add_argument("--github-proxy", default=os.environ.get("MARQDO_GITHUB_DOWNLOAD_PROXY", ""),
                        help="Optional proxy prefix for GitHub asset downloads")
    parser.add_argument("--no-manifest", action="store_true", help="Do not upload MANIFEST.json / SHA256SUMS")
    parser.add_argument("--dry-run", action="store_true")
    parser.add_argument("--out", default=None)
    args = parser.parse_args(argv)

    if not REPO_RE.fullmatch(args.repo):
        print(f"mirror-s3: FAIL: invalid repo {args.repo!r}", file=sys.stderr)
        return 1
    if not TAG_RE.fullmatch(args.tag):
        print(f"mirror-s3: FAIL: invalid tag {args.tag!r}", file=sys.stderr)
        return 1

    endpoint = os.environ.get("MARQDO_S3_ENDPOINT", "")
    bucket = os.environ.get("MARQDO_S3_BUCKET", "")
    access_key = os.environ.get("MARQDO_S3_ACCESS_KEY", "")
    secret_key = os.environ.get("MARQDO_S3_SECRET_KEY", "")
    region = os.environ.get("MARQDO_S3_REGION", "us-east-1")

    if not args.dry_run and (not access_key or not secret_key):
        print("mirror-s3: FAIL: MARQDO_S3_ACCESS_KEY and MARQDO_S3_SECRET_KEY are required", file=sys.stderr)
        return 1

    prefix = args.prefix or default_prefix(args.repo, args.tag)
    source_release_url = f"https://github.com/{args.owner}/{args.repo}/releases/tag/{args.tag}"

    try:
        client = S3Client(
            endpoint=endpoint or "https://s3.cflmy.cn",
            bucket=bucket or "marqdo",
            access_key=access_key,
            secret_key=secret_key,
            region=region,
        )
        assets: list[dict] = []
        if args.local_dir:
            local_root = Path(args.local_dir)
            if not local_root.is_dir():
                raise MirrorS3Error(f"local directory does not exist: {local_root}")
            for path in sorted(local_root.iterdir()):
                if not path.is_file():
                    continue
                if path.name in {"MANIFEST.json", "SHA256SUMS"}:
                    continue
                size = path.stat().st_size
                if size < args.min_bytes:
                    continue
                assets.append({"name": path.name, "path": path, "size": size})
        else:
            release = fetch_github_release(args.owner, args.repo, args.tag)
            for item in sorted(release.get("assets") or [], key=lambda a: a.get("name", "")):
                size = int(item.get("size", 0))
                if size < args.min_bytes:
                    continue
                assets.append({
                    "name": item["name"],
                    "url": item["browser_download_url"],
                    "size": size,
                })
        if not assets:
            raise MirrorS3Error(f"no assets selected for {args.repo}@{args.tag}")
        report = mirror_assets(
            client=client,
            prefix=prefix,
            source_release_url=source_release_url,
            assets=assets,
            dry_run=args.dry_run,
            github_proxy=args.github_proxy,
            write_manifest=not args.no_manifest,
        )
    except (MirrorS3Error, OSError, ValueError) as error:
        print(f"mirror-s3: FAIL: {error}", file=sys.stderr)
        return 1

    text = json.dumps(report, ensure_ascii=False, indent=2, sort_keys=True) + "\n"
    if args.out:
        Path(args.out).write_text(text, encoding="utf-8")
    print(text, end="")
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
