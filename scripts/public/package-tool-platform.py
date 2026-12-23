#!/usr/bin/env python3
"""Build, test, package, and cold-install-smoke a Marqdo CLI Tool on Windows or macOS.

Used by the governed GitHub Actions release workflows for `marqdo-tool`
(`knowledge`, `lint`, `prove`, `view`) and `marqdo-ext` (`web-preview`).
Produces deterministic platform archives (`.zip` on Windows MSVC, `.tar.gz` on
macOS Apple Silicon) plus `.sha256` sidecars, updates `tool.json` entrypoint to
include `.exe` on Windows, and verifies cold install + real execution against
the platform's approved `marqdo` CLI runtime.
"""
from __future__ import annotations

import argparse
import datetime
import gzip
import hashlib
import json
import os
import shutil
import subprocess
import sys
import tarfile
import tempfile
import zipfile
from pathlib import Path

SUPPORTED_COMPONENTS = ("knowledge", "lint", "prove", "view", "web-preview")
SUPPORTED_TARGETS = {
    "x86_64-pc-windows-msvc": ("windows-2022", "zip", ".exe"),
    "aarch64-apple-darwin": ("macos-15", "tar.gz", ""),
}

KNOWLEDGE_COPY_FILES = (
    "README.md",
    "LICENSE-APACHE",
    "CHANGELOG.md",
    "docs/STATUS.md",
    "docs/ci.md",
    "docs/releasing.md",
)
KNOWLEDGE_COPY_TREES = (
    "docs/architecture",
    "docs/releases",
    "examples",
    "spec",
)
SKIP_TREE_PARTS = {".git", ".marqdo", "target", "dist", ".cargo-home", ".scratch"}
SKIP_SUFFIXES = {".sqlite", ".sqlite-journal", ".sqlite-wal", ".sqlite-shm"}


def fail(message: str) -> "NoReturn":
    print(f"package-tool-platform: FAIL: {message}", file=sys.stderr)
    raise SystemExit(1)


def run(
    cmd: list[str],
    *,
    cwd: Path,
    env: dict[str, str] | None = None,
    capture: bool = False,
) -> subprocess.CompletedProcess[str]:
    print(f"+ ({cwd}) {' '.join(cmd)}", flush=True)
    result = subprocess.run(
        cmd,
        cwd=cwd,
        env=env,
        text=True,
        encoding="utf-8",
        errors="replace",
        capture_output=capture,
    )
    if result.returncode != 0:
        if capture:
            if result.stdout:
                print(result.stdout, file=sys.stderr)
            if result.stderr:
                print(result.stderr, file=sys.stderr)
        fail(f"command exited with {result.returncode}: {' '.join(cmd)}")
    return result


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def git_commit_time(workspace: Path) -> datetime.datetime:
    completed = subprocess.run(
        ["git", "-C", str(workspace), "show", "-s", "--format=%ct", "HEAD"],
        capture_output=True,
        text=True,
    )
    if completed.returncode == 0 and completed.stdout.strip().isdigit():
        return datetime.datetime.fromtimestamp(
            int(completed.stdout.strip()), tz=datetime.timezone.utc
        )
    return datetime.datetime(2026, 1, 1, tzinfo=datetime.timezone.utc)


def resolve_approved_cli(runtimes_path: Path, platform: str) -> tuple[str, str]:
    data = json.loads(runtimes_path.read_text(encoding="utf-8"))
    records = [r for r in data.get("records", []) if r.get("state") == "accepted"]
    if not records:
        fail(f"no accepted runtime record in {runtimes_path}")
    current = data.get("current")
    record = next((r for r in records if r.get("pair_id") == current), records[-1])
    assets = (record.get("cli") or {}).get("assets") or []
    for asset in assets:
        if asset.get("platform") == platform:
            return asset["url"], asset["sha256"]
    fail(f"no approved CLI asset for platform {platform} in {runtimes_path}")


def fetch_and_extract_cli(
    *,
    fetch_script: Path,
    cli_url: str,
    cli_sha256: str,
    exe_suffix: str,
    temp_root: Path,
) -> Path:
    archive_path = temp_root / "cli-runtime"
    run(
        [
            sys.executable,
            str(fetch_script),
            "--url",
            cli_url,
            "--sha256",
            cli_sha256,
            "--out",
            str(archive_path),
        ],
        cwd=temp_root,
    )
    extract_dir = temp_root / "cli"
    extract_dir.mkdir(parents=True, exist_ok=True)
    name = cli_url.rsplit("/", 1)[-1]
    if name.endswith(".zip"):
        with zipfile.ZipFile(archive_path) as zf:
            zf.extractall(extract_dir)
    elif name.endswith((".tar.gz", ".tgz")):
        with tarfile.open(archive_path, "r:gz") as tf:
            tf.extractall(extract_dir)
    else:
        target = extract_dir / f"marqdo{exe_suffix}"
        shutil.copyfile(archive_path, target)
    expected_name = f"marqdo{exe_suffix}"
    matches = [p for p in sorted(extract_dir.rglob(expected_name)) if p.is_file()]
    if not matches:
        fail(f"extracted CLI archive does not contain {expected_name}")
    cli_bin = matches[0]
    if not exe_suffix:
        cli_bin.chmod(0o755)
        worker = cli_bin.with_name("marqdo-provider-worker")
        if worker.is_file():
            worker.chmod(0o755)
    return cli_bin


def run_component_tests_and_build(
    component: str,
    component_dir: Path,
    target: str,
    exe_suffix: str,
    cli_bin: Path,
    source_sha: str,
) -> Path:
    env = os.environ.copy()
    if component == "prove":
        env["MARQDO_BUILD_SOURCE_SHA"] = source_sha
    if component == "lint":
        # plan.json marks lint requires.cli=false; keep MARQDO_BIN unset during
        # cargo test and verify live CLI execution in cold_install_smoke below.
        env.pop("MARQDO_BIN", None)
    else:
        env["MARQDO_BIN"] = str(cli_bin)
    if component == "view" and target == "x86_64-pc-windows-msvc":
        # Integration tests in view/tests use a POSIX #!/bin/sh FakeCore helper;
        # run all unit tests here and verify real CLI integration in cold smoke.
        run(["cargo", "test", "--lib", "--bins", "--locked"], cwd=component_dir, env=env)
    elif component == "view":
        run(["cargo", "test", "--workspace", "--locked"], cwd=component_dir, env=env)
    elif component == "web-preview":
        run(
            ["cargo", "clippy", "--all-targets", "--locked", "--", "-D", "warnings"],
            cwd=component_dir,
            env=env,
        )
        run(["cargo", "test", "--locked"], cwd=component_dir, env=env)
    else:
        run(["cargo", "test", "--locked"], cwd=component_dir, env=env)

    run(["cargo", "build", "--release", "--locked"], cwd=component_dir, env=env)
    binary = component_dir / "target" / "release" / f"marqdo-{component}{exe_suffix}"
    if not binary.is_file():
        fail(f"missing release binary after build: {binary}")
    return binary


def copy_filtered_tree(src_root: Path, rel_tree: str, stage: Path) -> None:
    source = src_root / rel_tree
    if not source.is_dir():
        fail(f"missing required directory {source}")
    for path in sorted(source.rglob("*")):
        rel = path.relative_to(src_root)
        if path.is_dir() or path.suffix in SKIP_SUFFIXES:
            continue
        if any(part in SKIP_TREE_PARTS for part in rel.parts):
            continue
        dest = stage / rel
        dest.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(path, dest)


def write_tool_json(
    source_manifest: Path | None,
    *,
    dest: Path,
    component: str,
    version: str,
    exe_suffix: str,
) -> dict:
    if source_manifest is not None:
        manifest = json.loads(source_manifest.read_text(encoding="utf-8"))
        if manifest.get("version") != version:
            fail(
                f"{source_manifest} version {manifest.get('version')!r} != {version!r}"
            )
    else:
        manifest = {
            "schema": "marqdo.cli-tool",
            "name": "cflmy.marqdo-web-preview",
            "version": version,
            "command": "web",
            "entrypoint": f"bin/marqdo-web-preview{exe_suffix}",
            "requires": {
                "protocols": {
                    "marqdo.analysis": {
                        "features": [
                            "marqdo.analysis.document_ast",
                            "marqdo.analysis.function_signature",
                        ]
                    }
                }
            },
        }
    manifest["entrypoint"] = f"bin/marqdo-{component}{exe_suffix}"
    dest.write_text(
        json.dumps(manifest, indent=2, ensure_ascii=False) + "\n", encoding="utf-8"
    )
    return manifest


def assemble_bundle(
    *,
    component: str,
    version: str,
    target: str,
    exe_suffix: str,
    workspace: Path,
    component_dir: Path,
    binary: Path,
    source_sha: str,
    commit_time: datetime.datetime,
    stage_parent: Path,
) -> tuple[str, Path, dict]:
    if component == "knowledge":
        bundle_name = f"marqdo-knowledge-{version}-{target}"
    elif component == "lint":
        bundle_name = "marqdo-lint"
    elif component == "prove":
        bundle_name = "marqdo-prove-tool"
    elif component == "view":
        bundle_name = "marqdo-view"
    elif component == "web-preview":
        bundle_name = "marqdo-web-preview"
    else:
        fail(f"unsupported component {component}")

    stage = stage_parent / bundle_name
    if stage.exists():
        shutil.rmtree(stage)
    (stage / "bin").mkdir(parents=True)
    bin_name = f"marqdo-{component}{exe_suffix}"
    dest_bin = stage / "bin" / bin_name
    shutil.copyfile(binary, dest_bin)
    if not exe_suffix:
        dest_bin.chmod(0o755)

    if component == "knowledge":
        for name in KNOWLEDGE_COPY_FILES:
            src = component_dir / name
            if not src.is_file():
                fail(f"missing required file {src}")
            dst = stage / name
            dst.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(src, dst)
        for tree in KNOWLEDGE_COPY_TREES:
            copy_filtered_tree(component_dir, tree, stage)
        manifest = write_tool_json(
            component_dir / "packaging" / "tool.json",
            dest=stage / "tool.json",
            component=component,
            version=version,
            exe_suffix=exe_suffix,
        )
        (stage / "SOURCE_SHA").write_text(source_sha + "\n", encoding="utf-8")
        files = []
        for path in sorted(stage.rglob("*")):
            if not path.is_file():
                continue
            rel = path.relative_to(stage).as_posix()
            if rel in {"FILES.sha256", "RELEASE_INFO.json"}:
                continue
            files.append((rel, sha256_file(path), path.stat().st_size))
        (stage / "FILES.sha256").write_text(
            "".join(f"{digest}  {rel}\n" for rel, digest, _ in files),
            encoding="utf-8",
        )
        info = {
            "schema": "marqdo.knowledge.release-info",
            "schema_version": 1,
            "product": "marqdo-knowledge",
            "product_version": version,
            "channel": "beta" if "-" in version else "stable",
            "target": target,
            "build_profile": "release",
            "source_sha": source_sha,
            "commit_time_utc": commit_time.strftime("%Y-%m-%dT%H:%M:%SZ"),
            "protocols": {
                "marqdo.cli-tool": {},
                "marqdo.analysis": {
                    "features": [
                        "marqdo.analysis.document_ast",
                        "marqdo.analysis.function_signature",
                    ]
                },
                "sqlite_schema": 1,
                "okf": "0.3",
            },
            "binaries": {
                bin_name: {
                    "sha256": sha256_file(dest_bin),
                    "size": dest_bin.stat().st_size,
                }
            },
            "files_manifest": "FILES.sha256",
            "files_manifest_sha256": sha256_file(stage / "FILES.sha256"),
            "file_count": len(files) + 2,
            "known_limitations": "docs/STATUS.md",
        }
        (stage / "RELEASE_INFO.json").write_text(
            json.dumps(info, indent=2, sort_keys=True, ensure_ascii=False) + "\n",
            encoding="utf-8",
        )
    elif component == "lint":
        manifest = write_tool_json(
            component_dir / "tool.json",
            dest=stage / "tool.json",
            component=component,
            version=version,
            exe_suffix=exe_suffix,
        )
        for optional in ("README.md", "LICENSE", "LICENSE-APACHE", "LICENSE-MIT"):
            src = component_dir / optional
            if src.is_file():
                shutil.copyfile(src, stage / optional)
    elif component == "prove":
        manifest = write_tool_json(
            component_dir / "tool.json",
            dest=stage / "tool.json",
            component=component,
            version=version,
            exe_suffix=exe_suffix,
        )
        lean_dst = stage / "lean"
        lean_dst.mkdir(parents=True, exist_ok=True)
        shutil.copytree(
            component_dir / "lean" / "MarqdoProof", lean_dst / "MarqdoProof"
        )
        skill_proof_src = component_dir / "lean" / "skill-proof"
        if skill_proof_src.is_dir():
            shutil.copytree(skill_proof_src, lean_dst / "skill-proof")
        for fname in (
            "MarqdoProof.lean",
            "lakefile.toml",
            "lake-manifest.json",
            "lean-toolchain",
        ):
            shutil.copyfile(component_dir / "lean" / fname, lean_dst / fname)
    elif component == "view":
        manifest = write_tool_json(
            component_dir / "tool.json",
            dest=stage / "tool.json",
            component=component,
            version=version,
            exe_suffix=exe_suffix,
        )
        for fname in (
            "README.md",
            "COMPATIBILITY.md",
            "CHANGELOG.md",
            "LICENSE-MIT",
            "LICENSE-APACHE",
        ):
            shutil.copyfile(component_dir / fname, stage / fname)
        (stage / "SOURCE_SHA").write_text(source_sha + "\n", encoding="utf-8")
        files = []
        for path in sorted(stage.rglob("*")):
            if not path.is_file():
                continue
            rel = path.relative_to(stage).as_posix()
            if rel in {"RELEASE_INFO.json", "SHA256SUMS"}:
                continue
            files.append(
                {
                    "path": rel,
                    "size": path.stat().st_size,
                    "sha256": sha256_file(path),
                }
            )
        info = {
            "schema": "marqdo.view-release-info",
            "schema_version": 1,
            "tool_name": "marqdo-view",
            "tool_version": version,
            "command": "view",
            "target": target,
            "source_sha": source_sha,
            "requires": {"api_revision": 1, "analysis": 3, "observation": 1},
            "release": {
                "product_range": ">=3.0.0-rc.3,<4.0.0",
                "markdown_profile": "marqdo.md.v1",
                "platform": target,
            },
            "files": files,
        }
        (stage / "RELEASE_INFO.json").write_text(
            json.dumps(info, indent=2, sort_keys=True) + "\n", encoding="utf-8"
        )
        (stage / "SHA256SUMS").write_text(
            "".join(f"{e['sha256']}  {e['path']}\n" for e in files),
            encoding="utf-8",
        )
    elif component == "web-preview":
        manifest = write_tool_json(
            None,
            dest=stage / "tool.json",
            component=component,
            version=version,
            exe_suffix=exe_suffix,
        )
        shutil.copyfile(component_dir / "LICENSE", stage / "LICENSE")
        shutil.copyfile(
            workspace / "web-design" / "LICENSE", stage / "LICENSE-web-design"
        )
    else:
        fail(f"unsupported component {component}")

    return bundle_name, stage, manifest


def write_deterministic_archive(
    *,
    stage: Path,
    bundle_name: str,
    archive_path: Path,
    suffix: str,
    commit_time: datetime.datetime,
) -> None:
    archive_path.parent.mkdir(parents=True, exist_ok=True)
    if archive_path.exists():
        archive_path.unlink()

    if suffix == "zip":
        dt = (
            max(commit_time.year, 1980),
            commit_time.month,
            commit_time.day,
            commit_time.hour,
            commit_time.minute,
            commit_time.second - (commit_time.second % 2),
        )
        with zipfile.ZipFile(
            archive_path, "w", compression=zipfile.ZIP_DEFLATED, compresslevel=9
        ) as zf:
            for path in sorted(stage.rglob("*")):
                if path.is_dir():
                    continue
                rel = path.relative_to(stage).as_posix()
                zi = zipfile.ZipInfo(f"{bundle_name}/{rel}", date_time=dt)
                zi.compress_type = zipfile.ZIP_DEFLATED
                zi.external_attr = (0o755 if rel.startswith("bin/") else 0o644) << 16
                zf.writestr(zi, path.read_bytes())
    elif suffix == "tar.gz":
        mtime = int(commit_time.timestamp())
        with archive_path.open("wb") as raw_file:
            with gzip.GzipFile(
                filename="", mode="wb", fileobj=raw_file, mtime=0, compresslevel=9
            ) as compressed:
                with tarfile.open(
                    fileobj=compressed, mode="w", format=tarfile.GNU_FORMAT
                ) as tar:
                    for path in sorted(stage.rglob("*")):
                        rel = path.relative_to(stage).as_posix()
                        info = tarfile.TarInfo(name=f"{bundle_name}/{rel}")
                        info.uid = 0
                        info.gid = 0
                        info.uname = ""
                        info.gname = ""
                        info.mtime = mtime
                        if path.is_dir():
                            info.type = tarfile.DIRTYPE
                            info.mode = 0o755
                            tar.addfile(info)
                        else:
                            info.type = tarfile.REGTYPE
                            info.mode = 0o755 if rel.startswith("bin/") else 0o644
                            info.size = path.stat().st_size
                            with path.open("rb") as handle:
                                tar.addfile(info, handle)
    else:
        fail(f"unsupported archive suffix {suffix}")

    digest = sha256_file(archive_path)
    sidecar = archive_path.with_name(archive_path.name + ".sha256")
    sidecar.write_text(f"{digest}  {archive_path.name}\n", encoding="utf-8")
    print(f"archive: {archive_path.name} ({archive_path.stat().st_size} B, sha256:{digest})")


def cold_install_smoke(
    *,
    component: str,
    version: str,
    suffix: str,
    exe_suffix: str,
    bundle_name: str,
    manifest: dict,
    archive_path: Path,
    cli_bin: Path,
    workspace: Path,
    temp_root: Path,
) -> None:
    smoke_dir = temp_root / f"smoke-{component}"
    if smoke_dir.exists():
        shutil.rmtree(smoke_dir)
    smoke_dir.mkdir(parents=True)

    if suffix == "zip":
        with zipfile.ZipFile(archive_path) as zf:
            zf.extractall(smoke_dir)
    else:
        with tarfile.open(archive_path, "r:gz") as tf:
            tf.extractall(smoke_dir)

    extracted_bundle = smoke_dir / bundle_name
    tool_json = extracted_bundle / "tool.json"
    if not tool_json.is_file():
        fail(f"extracted archive missing {tool_json}")
    extracted_bin = extracted_bundle / manifest["entrypoint"]
    if not extracted_bin.is_file():
        fail(f"extracted archive missing entrypoint {extracted_bin}")

    if component != "web-preview":
        ver_out = run([str(extracted_bin), "--version"], cwd=smoke_dir, capture=True)
        if version not in ver_out.stdout:
            fail(
                f"{extracted_bin} --version did not contain {version!r}: {ver_out.stdout!r}"
            )
        print(f"direct binary smoke PASS: {ver_out.stdout.strip()}")

    env = os.environ.copy()
    env["MARQDO_TOOL_HOME"] = str(smoke_dir / "tool-home")
    env["MARQDO_BIN"] = str(cli_bin)

    command = manifest["command"]
    run([str(cli_bin), "tool", "install", str(tool_json)], cwd=smoke_dir, env=env)
    if component == "web-preview":
        fixture = workspace / "web-preview" / "tests" / "fixture" / "index.mq.md"
        run(
            [str(cli_bin), "web", "check", str(fixture), "--unit", "工作台"],
            cwd=smoke_dir,
            env=env,
        )
        preview_dir = smoke_dir / "preview"
        run(
            [
                str(cli_bin),
                "web",
                "preview",
                str(fixture),
                "--unit",
                "工作台",
                "--out",
                str(preview_dir),
                "--theme",
                "light",
            ],
            cwd=smoke_dir,
            env=env,
        )
        index_html = preview_dir / "index.html"
        if not index_html.is_file() or "Content-Security-Policy" not in index_html.read_text(
            encoding="utf-8"
        ):
            fail(f"web preview did not produce valid CSP HTML at {index_html}")
        handoff_md = smoke_dir / "handoff.md"
        run(
            [
                str(cli_bin),
                "web",
                "handoff",
                str(fixture),
                "--unit",
                "工作台",
                "--out",
                str(handoff_md),
            ],
            cwd=smoke_dir,
            env=env,
        )
        if not handoff_md.is_file() or handoff_md.stat().st_size == 0:
            fail(f"web handoff did not produce {handoff_md}")
    else:
        cli_out = run(
            [str(cli_bin), command, "--version"], cwd=smoke_dir, env=env, capture=True
        )
        if version not in cli_out.stdout:
            fail(
                f"marqdo {command} --version did not contain {version!r}: {cli_out.stdout!r}"
            )
        print(f"CLI dispatch smoke PASS: {cli_out.stdout.strip()}")
        if component == "prove":
            lib_out = run(
                [str(cli_bin), "prove", "library", "--json"],
                cwd=smoke_dir,
                env=env,
                capture=True,
            )
            lib_info = json.loads(lib_out.stdout)
            if (
                lib_info.get("bundled") is not True
                or lib_info.get("mathlib_required") is not False
                or len(lib_info.get("modules") or []) != 3
            ):
                fail(f"prove library --json unexpected payload: {lib_out.stdout!r}")
            print("prove library smoke PASS")

    run([str(cli_bin), "tool", "remove", command], cwd=smoke_dir, env=env)
    print(f"cold-install smoke PASS: {component} ({version})")


def main(argv: list[str]) -> int:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    if hasattr(sys.stderr, "reconfigure"):
        sys.stderr.reconfigure(encoding="utf-8", errors="replace")
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--component", required=True, choices=SUPPORTED_COMPONENTS)
    parser.add_argument("--version", required=True)
    parser.add_argument("--target", required=True, choices=sorted(SUPPORTED_TARGETS))
    parser.add_argument("--workspace", required=True, type=Path)
    parser.add_argument("--out-dir", required=True, type=Path)
    parser.add_argument("--runtimes", required=True, type=Path)
    parser.add_argument("--cli-url", default="")
    parser.add_argument("--cli-sha256", default="")
    args = parser.parse_args(argv)

    platform, suffix, exe_suffix = SUPPORTED_TARGETS[args.target]
    workspace = args.workspace.resolve()
    component_dir = workspace / args.component
    if not component_dir.is_dir():
        fail(f"component directory not found: {component_dir}")

    source_sha = subprocess.run(
        ["git", "-C", str(workspace), "rev-parse", "HEAD"],
        check=True,
        capture_output=True,
        text=True,
    ).stdout.strip()
    commit_time = git_commit_time(workspace)

    with tempfile.TemporaryDirectory(prefix=f"marqdo-{args.component}-") as tmp:
        temp_root = Path(tmp)
        cli_url = args.cli_url.strip()
        cli_sha256 = args.cli_sha256.strip()
        if not cli_url:
            cli_url, cli_sha256 = resolve_approved_cli(args.runtimes.resolve(), platform)
        fetch_script = Path(__file__).resolve().parent / "fetch-runtime.py"
        cli_bin = fetch_and_extract_cli(
            fetch_script=fetch_script,
            cli_url=cli_url,
            cli_sha256=cli_sha256,
            exe_suffix=exe_suffix,
            temp_root=temp_root,
        )

        binary = run_component_tests_and_build(
            args.component, component_dir, args.target, exe_suffix, cli_bin, source_sha
        )

        bundle_name, stage, manifest = assemble_bundle(
            component=args.component,
            version=args.version,
            target=args.target,
            exe_suffix=exe_suffix,
            workspace=workspace,
            component_dir=component_dir,
            binary=binary,
            source_sha=source_sha,
            commit_time=commit_time,
            stage_parent=temp_root / "stage",
        )
        archive_name = f"marqdo-{args.component}-{args.version}-{args.target}.{suffix}"
        archive_path = args.out_dir.resolve() / archive_name
        write_deterministic_archive(
            stage=stage,
            bundle_name=bundle_name,
            archive_path=archive_path,
            suffix=suffix,
            commit_time=commit_time,
        )
        cold_install_smoke(
            component=args.component,
            version=args.version,
            suffix=suffix,
            exe_suffix=exe_suffix,
            bundle_name=bundle_name,
            manifest=manifest,
            archive_path=archive_path,
            cli_bin=cli_bin,
            workspace=workspace,
            temp_root=temp_root,
        )
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
