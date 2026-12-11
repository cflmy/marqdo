#!/usr/bin/env python3
"""Fetch an approved public runtime artifact with strict transport safety.

Only HTTPS URLs on GitHub's release hosts are accepted, redirects are limited
and re-validated, the size is bounded and the declared SHA-256 must match.  No
archive is extracted here; consumers materialise it themselves.
"""
from __future__ import annotations

import argparse
import hashlib
import sys
import urllib.parse
import urllib.request

ALLOWED_HOSTS = {
    "github.com",
    "objects.githubusercontent.com",
    "release-assets.githubusercontent.com",
}
MAX_BYTES = 1024 * 1024 * 1024
MAX_REDIRECTS = 5


class FetchError(Exception):
    pass


def validate_url(url: str) -> str:
    parsed = urllib.parse.urlparse(url)
    if parsed.scheme != "https":
        raise FetchError(f"only https URLs are allowed: {url}")
    if parsed.hostname not in ALLOWED_HOSTS:
        raise FetchError(f"host is not an approved GitHub release host: {parsed.hostname}")
    return url


def open_checked(url: str):
    current = validate_url(url)
    for _ in range(MAX_REDIRECTS + 1):
        request = urllib.request.Request(current, headers={"User-Agent": "marqdo-fetch-runtime/1"})
        opener = urllib.request.build_opener(NoRedirect)
        try:
            response = opener.open(request, timeout=120)
        except urllib.error.HTTPError as error:
            if error.code in (301, 302, 303, 307, 308) and error.headers.get("Location"):
                current = validate_url(urllib.parse.urljoin(current, error.headers["Location"]))
                continue
            raise FetchError(f"HTTP {error.code} for {current}") from None
        return response, current
    raise FetchError("too many redirects")


class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None


def fetch(url: str, out) -> tuple[str, int]:
    response, final_url = open_checked(url)
    digest = hashlib.sha256()
    total = 0
    with response:
        while True:
            chunk = response.read(1024 * 1024)
            if not chunk:
                break
            total += len(chunk)
            if total > MAX_BYTES:
                raise FetchError(f"artifact exceeds {MAX_BYTES} bytes")
            digest.update(chunk)
            out.write(chunk)
    return "sha256:" + digest.hexdigest(), total


def main(argv: list[str]) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--url", required=True)
    parser.add_argument("--out", required=True)
    parser.add_argument("--sha256", default=None)
    args = parser.parse_args(argv)
    try:
        with open(args.out, "wb") as handle:
            digest, size = fetch(args.url, handle)
    except (FetchError, OSError) as error:
        print(f"fetch-runtime: FAIL: {error}", file=sys.stderr)
        return 1
    expected = args.sha256
    if expected:
        expected = expected.removeprefix("sha256:").lower()
        if expected != digest.removeprefix("sha256:"):
            print(f"fetch-runtime: FAIL: sha256 mismatch: expected {expected} got {digest}",
                  file=sys.stderr)
            return 1
    print(f"fetch-runtime: PASS {size} {digest}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
