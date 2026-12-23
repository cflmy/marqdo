#!/usr/bin/env python3
"""Cold acceptance of the publicly released CLI, Knowledge, View and Std Bundle."""

import argparse
import hashlib
import importlib.util
import json
import os
from pathlib import Path, PurePosixPath
import re
import subprocess
import tarfile
import tempfile
from urllib.error import URLError
from zipfile import ZipFile

HERE = Path(__file__).resolve().parent
FETCH_SPEC = importlib.util.spec_from_file_location("fetch_runtime", HERE / "fetch-runtime.py")
fetch_runtime = importlib.util.module_from_spec(FETCH_SPEC)
FETCH_SPEC.loader.exec_module(fetch_runtime)
TARGETS = ("x86_64-unknown-linux-gnu", "x86_64-pc-windows-msvc", "aarch64-apple-darwin")
VERSION = r"[0-9]+\.[0-9]+\.[0-9]+(?:-[0-9A-Za-z.-]+)?"
SHA = re.compile("[a-f0-9]{40}")
DIGEST = re.compile("[a-f0-9]{64}")


def require(check, message):
    if not check:
        raise ValueError(message)


def verified_file(repo, tag, name, digest, folder, cache):
    require(DIGEST.fullmatch(digest), f"invalid approved SHA-256 for {name}")
    require(re.fullmatch(r"[A-Za-z0-9._-]+", name), f"invalid release asset name {name!r}")
    path = folder / name
    if cache:
        path.write_bytes((cache / repo / name).read_bytes())
    else:
        with path.open("wb") as output:
            fetch_runtime.fetch(f"https://github.com/cflmy/{repo}/releases/download/{tag}/{name}", output)
    require(hashlib.sha256(path.read_bytes()).hexdigest() == digest, f"asset {name} failed SHA-256 verification")
    return path


def extract(path, folder):
    if path.name.endswith(".zip"):
        with ZipFile(path) as archive:
            require(all(not (PurePosixPath(name).is_absolute() or ".." in PurePosixPath(name).parts
                             or ":" in name or chr(92) in name) for name in archive.namelist()),
                    f"unsafe archive entry in {path.name}")
            archive.extractall(folder)
    else:
        with tarfile.open(path, "r:gz") as archive:
            archive.extractall(folder, filter="data")


def release_archive(component, spec, target, folder, cache):
    repo = {"cli": "marqdo-cli", "knowledge": "marqdo-tool", "view": "marqdo-tool"}[component]
    prefix = {"cli": "v", "knowledge": "knowledge-v", "view": "view-v"}[component]
    tag = spec["tag"]
    require(re.fullmatch(f"{prefix}{VERSION}", tag) and SHA.fullmatch(spec["source_sha"]),
            f"invalid release identity for {component}")
    index_path = verified_file(repo, tag, "release-evidence.json", spec["index_sha256"], folder, cache)
    index = json.loads(index_path.read_bytes())
    for field, value in (("repository", f"cflmy/{repo}"), ("component_id", component),
                         ("tag", tag), ("source_sha", spec["source_sha"])):
        require(index[field] == value, f"{tag}: release evidence {field} differs from the pinned identity")
    version = tag.removeprefix(prefix)
    package = {"cli": "marqdo", "knowledge": "marqdo-knowledge", "view": "marqdo-view"}[component]
    suffix = "zip" if target == "x86_64-pc-windows-msvc" else "tar.gz"
    archive_name = f"{package}-{version}-{target}.{suffix}"
    asset, = [item for item in index["assets"] if item["name"] == archive_name and item["target"] == target]
    archive = verified_file(repo, tag, archive_name, asset["sha256"], folder, cache)
    require(archive.stat().st_size == asset["size"], f"{archive_name}: size mismatch")
    package_root = folder / "install"
    extract(archive, package_root)
    path, = package_root.glob("*/RELEASE_INFO.json")
    info = json.loads(path.read_bytes())
    if component == "view":
        require(info["target"] == target and info["source_sha"] == spec["source_sha"]
                and info["tool_version"] == version,
                f"{archive_name}: embedded release identity mismatch")
        files = info.get("files")
        require(isinstance(files, list) and files, f"{archive_name}: missing files manifest in RELEASE_INFO.json")
        expected_bin = f"bin/marqdo-view{'.exe' if suffix == 'zip' else ''}"
        verified_paths = set()
        for entry in files:
            rel = entry["path"]
            rel_path = PurePosixPath(rel)
            require(not rel_path.is_absolute() and ".." not in rel_path.parts
                    and ":" not in rel and chr(92) not in rel,
                    f"{archive_name}: unsafe file path {rel!r} in RELEASE_INFO.json")
            file_path = path.parent / rel
            require(file_path.is_file(), f"{archive_name}: missing listed file {rel}")
            data = file_path.read_bytes()
            require(len(data) == entry["size"], f"{archive_name}: embedded size mismatch for {rel}")
            require(hashlib.sha256(data).hexdigest() == entry["sha256"],
                    f"embedded hash mismatch for {rel}")
            verified_paths.add(rel)
        require(expected_bin in verified_paths,
                f"{archive_name}: RELEASE_INFO.json does not cover {expected_bin}")
    else:
        target_field = "target_triple" if component == "cli" else "target"
        require(info[target_field] == target and info["source_sha"] == spec["source_sha"]
                and info["product_version"] == version,
                f"{archive_name}: embedded release identity mismatch")
        names = ["marqdo", "marqdo-provider-worker"] if component == "cli" else ["marqdo-knowledge"]
        binaries = path.parent if component == "cli" else path.parent / "bin"
        for stem in names:
            name = stem + (".exe" if suffix == "zip" else "")
            binary = binaries / name
            require(hashlib.sha256(binary.read_bytes()).hexdigest() == info["binaries"][name]["sha256"],
                    f"embedded hash mismatch for {name}")
    return path.parent, version, asset


def bundle_archive(spec, folder, cache):
    tag = spec["tag"]
    require(re.fullmatch(f"stdlib-v{VERSION}", tag) and SHA.fullmatch(spec["source_sha"]),
            "invalid Std Bundle release identity")
    version = tag.removeprefix("stdlib-v")
    evidence = json.loads(verified_file("marqdo-std", tag, "bundle-evidence.json",
                                       spec["index_sha256"], folder, cache).read_bytes())
    name = f"marqdo-stdlib-{version}.tar.gz"
    require(evidence["std_repo_commit"] == spec["source_sha"] and evidence["archive"] == name,
            "Std Bundle evidence does not bind the pinned source and archive")
    digest = evidence["archive_sha256"].removeprefix("sha256:")
    archive = verified_file("marqdo-std", tag, name, digest, folder, cache)
    require(archive.stat().st_size == evidence["archive_size"], "Std Bundle archive size mismatch")
    install = folder / "install"
    extract(archive, install)
    info = json.loads((install / "stdlib.json").read_bytes())
    require(info["version"] == version and info["digest"] == evidence["tree_digest"]
            and info["aliases_digest"] == evidence["aliases_digest"],
            "installed Std Bundle differs from the published build evidence")
    return install, {"name": name, "sha256": digest, "size": evidence["archive_size"]}


def exercise(cli, knowledge, bundle, version, knowledge_version, workspace,
             view=None, view_version=None, view_source_sha=None):
    env = dict(os.environ, MARQDO_TOOL_HOME=str(workspace / "tool-home"))
    env.pop("MARQDO_STDLIB_DIR", None)
    env.pop("MARQDO_BIN", None)
    binary = cli / ("marqdo.exe" if os.name == "nt" else "marqdo")

    def run(*args, success=True):
        result = subprocess.run([str(binary), *map(str, args)], cwd=workspace, env=env,
                                capture_output=True, encoding="utf-8", errors="replace", timeout=120)
        require((result.returncode == 0) == success,
                f"{' '.join(map(str, args))} exited {result.returncode}: {result.stderr}{result.stdout}")
        return result

    require(run("--version").stdout.strip() == f"marqdo {version}", "wrong CLI version")
    hello = cli / "examples/hello.mq.md"
    missing = run("run", hello, success=False)
    require(any(text in missing.stderr + missing.stdout for text in ("stdlib", "打印", "symbol.unknown")),
            "missing Bundle did not produce an explicit diagnostic")
    env["MARQDO_STDLIB_DIR"] = str(bundle)
    require("你好" in run("run", hello).stdout, "published Std Bundle did not execute its public print alias")
    run("tool", "install", knowledge / "tool.json")
    require(f"marqdo-knowledge {knowledge_version}" in run("knowledge", "--version").stdout,
            "wrong installed Knowledge version")

    project = workspace / "中文项目"
    (project / "config").mkdir(parents=True)
    (project / "history").mkdir()
    (project / "marqdo.yaml").write_text(
        "project:\n  name: 读数统计\n  version: 0.1.0\n  entry: index.mq.md\n", encoding="utf-8")
    code = "# @exec 统计\n\n## 读数汇总\n\n` params(读数) `\n\n`return 读数`\n"
    source = project / "index.mq.md"
    source.write_text(code, encoding="utf-8")
    (project / "history" / "excluded.md").write_text("# Unindexed sentinel\n", encoding="utf-8")
    scope = project / "config" / "scope.txt"
    scope.write_text("\ufeffhistory/**\n", encoding="utf-8")
    compiled = json.loads(run("knowledge", "compile", project, "--exclude-from", scope, "--summary", "--json").stdout)
    require(compiled["success"] and compiled["payload"]["documents"] == 1,
            "Knowledge did not compile the single in-scope Chinese project")
    query = ("knowledge", "query", "读数汇总", "--root", project, "--kind", "function")
    hits = json.loads(run(*query, "--json").stdout)["hits"]
    require(hits == json.loads(run(*query, "--format", "json").stdout)["hits"] and len(hits) == 1,
            "Knowledge JSON query spellings disagree on the expected callable")
    callable_info = hits[0]["callable"]
    require(callable_info["function_id"].startswith("root:读数统计@0.1.0::")
            and callable_info["signature"]["params"][0]["name"] == "读数",
            "Knowledge lost the Unicode project identity or padded parameter")
    checked = json.loads(run("knowledge", "check", project, "--json").stdout)
    require(checked["current"] and checked["payload"]["database"] == "current",
            "Knowledge check did not verify the current database")
    source.write_text(code + "\n变化\n", encoding="utf-8")
    stale = json.loads(run(*query, "--json", success=False).stdout)
    require(stale["error"]["code"] == "knowledge.database_stale", "query did not refuse a stale database")
    run("tool", "remove", "knowledge")

    if view is not None:
        run("tool", "install", view / "tool.json")
        view_ver = run("view", "--version").stdout
        require(f"marqdo-view {view_version} (source {view_source_sha})" in view_ver,
                f"wrong installed View version: {view_ver!r}")
        view_project = workspace / "view-multi-module"
        view_project.mkdir()
        (view_project / "marqdo.yaml").write_text(
            "project:\n  name: view-multi-module\n  version: 0.1.0\n"
            "  marqdo: \">=3.1.1-beta.2,<4.0.0\"\ndependencies: {}\n",
            encoding="utf-8")
        (view_project / "helper.mq.md").write_text(
            "## @exec area\n\n`params(r: Number)`\n\n`return 3.14 * r * r`\n",
            encoding="utf-8")
        (view_project / "index.mq.md").write_text(
            "---\nimport:\n  helper: \"./helper.mq.md\"\n---\n\n"
            "## @exec main\n\n`面积 = helper.area(r=2)`\n\n> **打印(面积)**\n",
            encoding="utf-8")
        verify_out = run("view", "verify", view_project / "index.mq.md").stdout
        require("result: PASS" in verify_out and "modules=" in verify_out,
                f"View multi-module verify did not pass: {verify_out}")
        export_dir = workspace / "view-export"
        run("view", "export", view_project / "index.mq.md", "--out", export_dir)
        index_html = (export_dir / "index.html").read_text(encoding="utf-8")
        require("helper.area" in index_html and "helper → ./helper.mq.md" in index_html,
                "View static export did not preserve multi-module call binding and import")
        run("tool", "remove", "view")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--target", required=True, choices=TARGETS)
    parser.add_argument("--out", required=True, type=Path)
    parser.add_argument("--asset-cache", type=Path, help="locally pre-fetched assets, verified by SHA-256")
    args = parser.parse_args()
    try:
        plan = json.loads(os.environ["MARQDO_PUBLISHED_RUNTIME"])
        with tempfile.TemporaryDirectory(prefix="marqdo-runtime-") as directory:
            work = Path(directory)
            for name in ("cli", "knowledge", "bundle", "project"):
                (work / name).mkdir()
            cli, version, cli_asset = release_archive("cli", plan["cli"], args.target, work / "cli", args.asset_cache)
            tool, tool_version, tool_asset = release_archive(
                "knowledge", plan["knowledge"], args.target, work / "knowledge", args.asset_cache)
            bundle, bundle_asset = bundle_archive(plan["bundle"], work / "bundle", args.asset_cache)
            view_dir = view_version = view_asset = view_source_sha = None
            if "view" in plan:
                (work / "view").mkdir()
                view_spec = plan["view"]
                view_source_sha = view_spec["source_sha"]
                view_dir, view_version, view_asset = release_archive(
                    "view", view_spec, args.target, work / "view", args.asset_cache)
            exercise(cli, tool, bundle, version, tool_version, work / "project",
                     view=view_dir, view_version=view_version, view_source_sha=view_source_sha)
        assets = {"cli": cli_asset, "knowledge": tool_asset, "bundle": bundle_asset}
        if view_asset is not None:
            assets["view"] = view_asset
        report = {"target": args.target, "root_public_sha": os.environ.get("GITHUB_SHA"),
                  "assets": assets, "pins": plan, "result": "PASS"}
        args.out.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
        label = "CLI, Knowledge, View and Std Bundle" if view_asset is not None else "CLI, Knowledge and Std Bundle"
        print(f"Published {label} PASS on {args.target}")
    except (ValueError, KeyError, OSError, URLError, fetch_runtime.FetchError, subprocess.TimeoutExpired) as error:
        parser.exit(1, f"published runtime acceptance: {error}\n")


if __name__ == "__main__":
    main()
