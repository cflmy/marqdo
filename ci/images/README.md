# Shared Marqdo CI images

The ecosystem publishes exactly these reusable runtime images to the Gitea
container registry, per released CLI version:

| Image | Contents | Consumers |
| --- | --- | --- |
| `git.cflmy.cn/cflmy/marqdo-ci-shell:3.0.0-rc.6` (`sha256:17d418…`) | Ubuntu 24.04 (glibc 2.39), git/curl/python3/build tools, released CLI 3.0.0-rc.6 + Bundle (`MARQDO_BIN`/`MARQDO_STDLIB_DIR` preset) | standard library, extension, conformance and reconcile lanes |
| `git.cflmy.cn/cflmy/marqdo-ci-rust:3.0.0-rc.6` (`sha256:0211c1…`) | shell image + pinned Rust 1.100 toolchain (rustfmt/clippy) + warm cargo cache | Design/Preview and Rust tool lanes |
| `git.cflmy.cn/cflmy/marqdo-ci-web:3.0.0-rc.6` (`sha256:8f9fc0…`) | Ubuntu 24.04 + Node 18/Playwright 1.49 Chromium（npmmirror 二进制源）+ released CLI 3.0.0-rc.6/Bundle + packaged preview web Tool | Web domain browser acceptance |

The 3.0.0-rc.5 images stay published for consumers that have not moved yet; both
release lines are immutable tags. Provenance and digests are recorded in
`docs/evidence/2026-12-01-ci-images-rc6.md`.

Rules:

- Tags are immutable and tied to one released CLI version; do not move a tag.
  A new CLI release publishes new tags; consumers update in reviewed PRs.
- Images are public for anonymous pull; CI never needs registry push credentials.
- Component lanes contain only their own `scripts/*` entry command. No per-repo
  image variance, apt installs, Rust toolchain downloads or CLI rebuilds.
- Core CLI keeps its specialized Rust/Windows-cross gates. The root ecosystem
  candidate uses the shared Rust toolchain to build the fixed CLI/Worker/Bundle
  combination. View and Web keep browser coverage in their own workflows.
- The images are CI infrastructure, not product releases; their provenance is
  recorded here and in `docs/evidence/`.
