#!/usr/bin/env python3
"""Build the official stdlib Bundle from a public marqdo-std checkout only.

This is the CLI-independent Bootstrap producer required by marqdo#119 section 4
and marqdo#120 Phase 3.  It deliberately does **not** read the internal Gitea
tree, internal gitlinks, a published CLI or any previously released Bundle: the
only inputs are

* an exact, clean public ``marqdo-std`` checkout (ordinary source directories
  produced by the public source projector), and
* the root-owned Bundle configuration (``scripts/stdlib-bundle.json``).

It reproduces the existing Bundle contract (``stdlib.json`` manifest, tree and
alias digests, ``marqdo.stdlib-package`` descriptor) so the accepted Bootstrap
Bundle is byte-comparable with the ecosystem producer
``scripts/build-stdlib.py``; it re-implements the digest and path validation so
a defect in one producer cannot silently agree with the other.

The archive is a deterministic gzip'd tar: entries are added in sorted order
with fixed mode/uid/gid/mtime and ``gzip`` mtime 0, so two clean builds must
produce the same SHA-256.  ``--reproduce`` performs a second independent build
and fails unless both archives are byte-identical.

Usage:

    python3 scripts/public/build-bootstrap-bundle.py \
        --stdlib-repo /path/to/marqdo-std \
        --config scripts/stdlib-bundle.json \
        --out build/bootstrap/bundle \
        --archive-dir build/bootstrap/dist \
        --reproduce --evidence build/bootstrap/evidence.json
"""

from __future__ import annotations

import argparse
import gzip
import hashlib
import io
import json
import os
import re
import sys
import tarfile
import tempfile
import tomllib
import unicodedata
from pathlib import Path

SCHEMA = "marqdo.bootstrap-bundle-evidence"
SCHEMA_VERSION = 1
PACKAGE_SCHEMA = "marqdo.stdlib-package"
MANIFEST = "stdlib.json"
MODULES = "modules"
PUBLISHED_SUFFIX = ".mq.md"
MAX_FILE_BYTES = 8_388_608
# The Bundle is a declarative source package; it must never ship executable
# payloads, archives or documentation siblings.
FORBIDDEN_SUFFIXES = (".exe", ".dll", ".so", ".dylib", ".zip", ".tar", ".gz", ".bin")


class BundleError(Exception):
    """An input cannot become the official Bundle."""


def nfc(value: str) -> str:
    return unicodedata.normalize("NFC", value)


def load_json(path: Path) -> dict:
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, UnicodeDecodeError, json.JSONDecodeError) as error:
        raise BundleError(f"cannot read {path}: {error}") from error
    if not isinstance(data, dict):
        raise BundleError(f"{path} must contain a JSON object")
    return data


def git_head(repo: Path) -> str:
    """Return HEAD and require a clean checkout (no worktree drift)."""
    if not (repo / ".git").exists():
        raise BundleError(f"not a git checkout: {repo}")
    import subprocess

    head = subprocess.run(
        ["git", "-C", str(repo), "rev-parse", "HEAD"], capture_output=True
    )
    if head.returncode != 0:
        raise BundleError(f"cannot read HEAD of {repo}: {head.stderr.decode(errors='replace')}")
    status = subprocess.run(
        ["git", "-C", str(repo), "status", "--porcelain"], capture_output=True
    )
    if status.returncode != 0:
        raise BundleError(f"cannot read worktree status of {repo}")
    if status.stdout.strip():
        raise BundleError(f"dirty stdlib checkout: {repo}; bootstrap inputs must be frozen")
    return head.stdout.decode().strip()


def read_catalog(repo: Path) -> list[dict]:
    path = repo / "components.toml"
    try:
        catalog = tomllib.loads(path.read_text(encoding="utf-8"))
    except (OSError, UnicodeDecodeError, tomllib.TOMLDecodeError) as error:
        raise BundleError(f"invalid {path}: {error}") from error
    components = catalog.get("component")
    if not isinstance(components, list):
        raise BundleError("components.toml has no [[component]] entries")
    return components


def read_config(path: Path) -> dict:
    config = load_json(path)
    for field in ("name", "version"):
        value = config.get(field)
        if not isinstance(value, str) or not value:
            raise BundleError(f"Bundle config has no non-empty `{field}`")
    if not re.match(r"^[0-9]+\.[0-9]+\.[0-9]+(-[0-9A-Za-z.-]+)?$", config["version"]):
        raise BundleError(f"Bundle version is not a SemVer prerelease: {config['version']!r}")
    aliases = config.get("public_aliases", [])
    if not isinstance(aliases, list):
        raise BundleError("Bundle config `public_aliases` must be a list")
    return config


def validate_published_path(relative: str, component_id: str) -> None:
    if not relative or relative.startswith("/"):
        raise BundleError(f"{component_id}: invalid published path {relative!r}")
    parts = relative.split("/")
    if any(part in ("", ".", "..") for part in parts):
        raise BundleError(f"{component_id}: unsafe published path {relative!r}")
    if any(part.startswith(".") for part in parts):
        raise BundleError(f"{component_id}: hidden path segment in {relative!r}")
    if "tests" in parts:
        raise BundleError(f"{component_id}: tests must not enter the Bundle: {relative!r}")
    if not relative.endswith(PUBLISHED_SUFFIX):
        raise BundleError(
            f"{component_id}: only {PUBLISHED_SUFFIX} files are published, got {relative!r}"
        )
    if nfc(relative) != relative:
        raise BundleError(f"{component_id}: published path is not NFC normalised: {relative!r}")


def collect_modules(component_dir: Path, component_id: str) -> dict[str, bytes]:
    modules_root = component_dir / MODULES
    if modules_root.is_symlink():
        raise BundleError(f"{component_id}: modules/ must not be a symlink")
    if not modules_root.is_dir():
        raise BundleError(f"{component_id}: missing modules/ directory")
    published: dict[str, bytes] = {}
    for current, dirs, files in os.walk(modules_root, followlinks=False):
        current_path = Path(current)
        for name in list(dirs):
            candidate = current_path / name
            if candidate.is_symlink():
                raise BundleError(f"{component_id}: symlink directory refused: {candidate}")
        for name in files:
            candidate = current_path / name
            if candidate.is_symlink() or not candidate.is_file():
                raise BundleError(
                    f"{component_id}: only regular module files are publishable: {candidate}"
                )
            relative = candidate.relative_to(modules_root).as_posix()
            if not relative.endswith(PUBLISHED_SUFFIX):
                # MODULES/README.md and other documentation stay repository-only,
                # matching scripts/build-stdlib.py.
                continue
            data = candidate.read_bytes()
            if len(data) > MAX_FILE_BYTES:
                raise BundleError(f"{component_id}: module exceeds {MAX_FILE_BYTES} bytes: {relative}")
            if relative.lower().endswith(FORBIDDEN_SUFFIXES):
                raise BundleError(f"{component_id}: executable payload refused: {relative}")
            validate_published_path(relative, component_id)
            if "\x00" in data.decode("utf-8", errors="ignore"):
                raise BundleError(f"{component_id}: NUL byte in module {relative}")
            published[relative] = data
    if not published:
        raise BundleError(
            f"{component_id}: active component publishes no {PUBLISHED_SUFFIX} modules"
        )
    return published


def resolve_active(repo: Path) -> list[dict]:
    active = []
    for component in read_catalog(repo):
        if component.get("kind") != "stdlib" or component.get("state") != "active":
            continue
        if component.get("release") != "base":
            raise BundleError(
                f'{component.get("id")}: active stdlib component must have release = "base"'
            )
        active.append(component)
    if not active:
        raise BundleError("no active stdlib component; nothing to publish")
    return active


def collect(repo: Path) -> tuple[dict[str, bytes], list[dict]]:
    files: dict[str, bytes] = {}
    identities: list[dict] = []
    owners: dict[str, str] = {}
    folded: dict[str, str] = {}
    for component in resolve_active(repo):
        component_id = str(component["id"])
        path = str(component["path"])
        component_dir = (repo / path).resolve()
        if repo.resolve() not in component_dir.parents:
            raise BundleError(f"{component_id}: component path escapes the checkout: {path!r}")
        if not component_dir.is_dir():
            raise BundleError(f"{component_id}: missing component directory {path!r}")
        modules = collect_modules(component_dir, component_id)
        for relative, data in modules.items():
            if relative in owners:
                raise BundleError(
                    f"duplicate published path {relative!r}: {owners[relative]} and {component_id}"
                )
            key = nfc(relative).casefold()
            if key in folded:
                raise BundleError(
                    f"case/NFC collision on {relative!r}: {folded[key]} and {component_id}"
                )
            owners[relative] = component_id
            folded[key] = component_id
            files[relative] = data
        identities.append(
            {"id": component_id, "path": path, "files": len(modules)}
        )
    return files, identities


def tree_digest(files: dict[str, bytes]) -> str:
    digest = hashlib.sha256()
    for relative in sorted(files):
        digest.update(relative.encode())
        digest.update(b"\0")
        digest.update(files[relative])
        digest.update(b"\0")
    return "sha256:" + digest.hexdigest()


def aliases_digest(aliases: list[dict]) -> str:
    digest = hashlib.sha256()
    for alias in sorted(
        aliases, key=lambda item: (item["target_module"], item["target_function"])
    ):
        digest.update(alias["target_module"].encode())
        digest.update(b"\0")
        digest.update(alias["target_function"].encode())
        digest.update(b"\0")
        for name in sorted(alias["public_names"]):
            digest.update(name.encode())
            digest.update(b"\0")
    return "sha256:" + digest.hexdigest()


def validate_aliases(aliases: list[dict], files: dict[str, bytes]) -> None:
    seen: set[str] = set()
    for alias in aliases:
        if not isinstance(alias, dict):
            raise BundleError("public alias entry must be an object")
        module = alias.get("target_module")
        function = alias.get("target_function")
        names = alias.get("public_names")
        if module not in files:
            raise BundleError(f"public alias targets missing module: {module!r}")
        if not isinstance(function, str) or not function:
            raise BundleError(f"public alias for {module} has no target_function")
        if not isinstance(names, list) or not names or not all(
            isinstance(name, str) and name for name in names
        ):
            raise BundleError(f"public alias for {module}.{function} has invalid names")
        for name in names:
            if name in seen:
                raise BundleError(f"public alias name declared twice: {name!r}")
            seen.add(name)
        if alias.get("expected_signature") != "params(值)":
            raise BundleError(
                f"public alias {module}.{function} must keep expected_signature params(值)"
            )
        if alias.get("effects") != ["host"]:
            raise BundleError(f"public alias {module}.{function} must keep effects [host]")


def build_manifest(config: dict, files: dict[str, bytes]) -> dict:
    aliases = config.get("public_aliases", [])
    validate_aliases(aliases, files)
    return {
        "name": config["name"],
        "version": config["version"],
        "digest": tree_digest(files),
        "public_aliases": aliases,
        "aliases_digest": aliases_digest(aliases),
    }


def write_tree(out: Path, manifest: dict, files: dict[str, bytes], force: bool) -> None:
    if out.exists():
        if not force:
            raise BundleError(f"output directory already exists: {out}")
        import shutil

        shutil.rmtree(out)
    out.parent.mkdir(parents=True, exist_ok=True)
    staging = Path(tempfile.mkdtemp(prefix=".bootstrap-bundle-", dir=str(out.parent)))
    try:
        for relative, data in files.items():
            target = staging / relative
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_bytes(data)
        (staging / MANIFEST).write_text(
            json.dumps(manifest, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
        )
        os.replace(staging, out)
    except BaseException:
        import shutil

        shutil.rmtree(staging, ignore_errors=True)
        raise


def pack_deterministic(bundle_dir: Path, archive_dir: Path, version: str) -> dict:
    """Pack the Bundle exactly like the existing `marqdo.stdlib-package` contract."""
    manifest = load_json(bundle_dir / MANIFEST)
    files = manifest.get("files")
    if not isinstance(files, list) or not files:
        # Accept a tree without an explicit file list (the official producer keeps
        # the canonical list in the descriptor instead) but derive it deterministically.
        files = sorted(
            path.relative_to(bundle_dir).as_posix()
            for path in bundle_dir.rglob("*")
            if path.is_file() and path.name != MANIFEST
        )
        files = sorted(files + [MANIFEST])
    archive_dir.mkdir(parents=True, exist_ok=True)
    archive = archive_dir / f"marqdo-stdlib-{version}.tar.gz"
    with archive.open("wb") as raw:
        with gzip.GzipFile(fileobj=raw, mode="wb", mtime=0, filename="") as gz:
            with tarfile.open(fileobj=gz, mode="w") as tar:
                for name in sorted(files):
                    path = bundle_dir / name
                    if not path.is_file():
                        raise BundleError(f"manifest names missing file: {name}")
                    data = path.read_bytes()
                    info = tarfile.TarInfo(name=name)
                    info.size = len(data)
                    info.mode = 0o644
                    info.uid = info.gid = 0
                    info.uname = info.gname = "root"
                    info.mtime = 0
                    tar.addfile(info, io.BytesIO(data))
    archive_sha = hashlib.sha256(archive.read_bytes()).hexdigest()
    descriptor = {
        "schema": PACKAGE_SCHEMA,
        "schema_version": 1,
        "name": manifest["name"],
        "version": version,
        "tree_digest": manifest["digest"],
        "aliases_digest": manifest["aliases_digest"],
        "archive": archive.name,
        "archive_sha256": f"sha256:{archive_sha}",
        "files": files,
    }
    descriptor_path = archive_dir / f"marqdo-stdlib-{version}.json"
    descriptor_path.write_text(
        json.dumps(descriptor, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )
    (archive_dir / f"{archive.name}.sha256").write_text(
        f"{archive_sha}  {archive.name}\n", encoding="utf-8"
    )
    return {
        "archive": archive.name,
        "archive_sha256": f"sha256:{archive_sha}",
        "archive_size": archive.stat().st_size,
        "descriptor": descriptor,
        "descriptor_path": str(descriptor_path),
        "files": files,
    }


def one_build(std_repo: Path, config_path: Path, out: Path, archive_dir: Path,
              force: bool) -> dict:
    head = git_head(std_repo)
    config = read_config(config_path)
    files, identities = collect(std_repo)
    manifest = build_manifest(config, files)
    write_tree(out, manifest, files, force)
    packaged = pack_deterministic(out, archive_dir, config["version"])
    return {
        "std_repo_commit": head,
        "config": {
            "name": config["name"],
            "version": config["version"],
            "sha256": "sha256:" + hashlib.sha256(config_path.read_bytes()).hexdigest(),
        },
        "components": identities,
        "tree_digest": manifest["digest"],
        "aliases_digest": manifest["aliases_digest"],
        "archive": packaged["archive"],
        "archive_sha256": packaged["archive_sha256"],
        "archive_size": packaged["archive_size"],
        "files": packaged["files"],
    }


def main(argv: list[str]) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--stdlib-repo", required=True,
                        help="exact clean public marqdo-std checkout")
    parser.add_argument("--config", required=True,
                        help="root-owned Bundle config (scripts/stdlib-bundle.json)")
    parser.add_argument("--out", required=True, help="unpacked Bundle output directory")
    parser.add_argument("--archive-dir", default=None,
                        help="directory for the deterministic archive+descriptor "
                             "(default: <out>/../dist)")
    parser.add_argument("--expected-commit", default=None,
                        help="require the checkout HEAD to equal this commit")
    parser.add_argument("--reproduce", action="store_true",
                        help="build twice with clean inputs and require identical bytes")
    parser.add_argument("--evidence", default=None, help="write the evidence JSON here")
    parser.add_argument("--force", action="store_true")
    args = parser.parse_args(argv)

    std_repo = Path(args.stdlib_repo).resolve()
    config_path = Path(args.config).resolve()
    out = Path(args.out).resolve()
    archive_dir = Path(args.archive_dir).resolve() if args.archive_dir else out.parent / "dist"

    try:
        head = git_head(std_repo)
        if args.expected_commit and head != args.expected_commit:
            raise BundleError(
                f"stdlib checkout HEAD {head} != expected commit {args.expected_commit}"
            )
        result = one_build(std_repo, config_path, out, archive_dir, args.force)
        if args.reproduce:
            with tempfile.TemporaryDirectory(prefix="bootstrap-repro-") as temp:
                temp_root = Path(temp)
                second = one_build(
                    std_repo, config_path,
                    temp_root / "bundle", temp_root / "dist", force=True,
                )
            if second["tree_digest"] != result["tree_digest"]:
                raise BundleError(
                    f"non-deterministic tree digest: {result['tree_digest']} != "
                    f"{second['tree_digest']}"
                )
            if second["archive_sha256"] != result["archive_sha256"]:
                raise BundleError(
                    f"non-deterministic archive: {result['archive_sha256']} != "
                    f"{second['archive_sha256']}"
                )
            result["reproduced"] = True
            result["reproduce_archive_sha256"] = second["archive_sha256"]
    except BundleError as error:
        print(f"build-bootstrap-bundle: error: {error}", file=sys.stderr)
        return 1

    evidence = {
        "schema": SCHEMA,
        "schema_version": SCHEMA_VERSION,
        "producer": "scripts/public/build-bootstrap-bundle.py",
        "producer_sha256": "sha256:" + hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
        "depends_on_cli": False,
        "deterministic": bool(args.reproduce),
        **result,
    }
    text = json.dumps(evidence, ensure_ascii=False, indent=2) + "\n"
    if args.evidence:
        evidence_path = Path(args.evidence)
        evidence_path.parent.mkdir(parents=True, exist_ok=True)
        evidence_path.write_text(text, encoding="utf-8")
    print(text, end="")
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
