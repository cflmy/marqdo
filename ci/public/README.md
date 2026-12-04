# Public GitHub Actions contract

This directory is owned by the root repository and is published only through the
single projector (`scripts/project-source.py`). The root public repository
`cflmy/marqdo` receives `workflows/` as `.github/workflows/`; every other public
repository receives the thin entries of `entries/<repository>/`. Never hand-edit
the generated public files: change the internal source and re-project.

## Authority

- GitHub Actions is the single authoritative CI/CD platform for candidate
  validation, builds, packaging, release and mirror verification.
- Woodpecker, Gitea Actions and any "second remote" build are retired.
- Gitee never builds: it receives the byte-identical assets of the GitHub
  Release through `mirror.yml` / `scripts/public/mirror-gitee.py`.
- A successful test run is never an automatic release authorization; releases
  run the protected `official-release` environment and the governed
  `release.yml` contract.

## Pinning

- Every thin entry calls the root contract at the exact public root commit
  (`cflmy/marqdo/.github/workflows/<name>.yml@<40-hex-sha>`); the projector
  replaces `__PUBLIC_ROOT_REF__` with the recorded public root SHA.
- Every `uses:` third-party action is pinned to a full commit SHA.
- Runner labels are fixed (`ubuntu-24.04`, `windows-2022`, `macos-14`); no
  `*-latest` label is an ABI contract.

## Required repository secrets (root public repository)

| Secret | Used by | Purpose |
| --- | --- | --- |
| `GITEE_TOKEN` | `mirror.yml` (`gitee-mirror` environment) | create the Gitee release and upload attachments |
| `GITEE_USERNAME` | `mirror.yml` | Gitee mirror account, defaults to `cflmy` |
| `PUBLIC_ROOT_DISPATCH_TOKEN` | `release.yml` (optional) | cross-repository `mirror-release` dispatch; when absent, `mirror.yml`/`reconcile.yml` pick the release up later |
| `PUBLIC_READ_TOKEN` | `reconcile.yml` (optional) | raises the GitHub API read limit |

No secret is exposed to `pull_request`/fork jobs. `release.yml` runs in
`official-release`; `mirror.yml` runs in `gitee-mirror`; both environments should
require manual approval and protected-branch/tag rules.

## Workflows

| Workflow | Trigger | Responsibility |
| --- | --- | --- |
| `candidate.yml` | called by thin entries | verify `SOURCE_MAP.json`, resolve the governed plan, fan out |
| `component-ci.yml` | reusable | run one approved component plan with optional public CLI/Bundle |
| `platform-build.yml` | reusable | native platform build, artifacts only |
| `integration.yml` | reusable/manual | real consumer regression with fixed public runtime artifacts |
| `release.yml` | reusable (protected environment) | verify frozen assets, create the GitHub Release, anonymous read-back |
| `mirror.yml` | dispatch/`repository_dispatch`/schedule | Gitee same-byte mirror and daily reconcile |
| `project-release.yml` | reusable/manual | merge accepted records into the single public index |
| `reconcile.yml` | schedule/manual | read-only reconciliation report |

## Verification status

The YAML files here have only been statically checked in this environment. No
GitHub Actions run for these workflows has been observed yet, so every build,
installer, release and mirror path they describe is **UNVERIFIED** until a real
run on GitHub-hosted runners exists. Maintainers must run `actionlint` (or the
equivalent) and a trial run before treating the pipeline as accepted evidence.

Known items to verify in the first real run:

- nested reusable workflow call `candidate.yml -> ./.github/workflows/component-ci.yml`
  (relative path resolution when `candidate.yml` itself is called cross-repository);
- `commands_json` materialisation in `component-ci.yml` (placeholder plan JSON);
- `platform-build` Rust/Node matrix setup on Windows/macOS runners;
- `release.yml` protected-environment permissions, `gh release` creation and
  anonymous read-back;
- `mirror.yml` Gitee release creation/attachment upload for a large asset.
