# 3.0.0-rc.6 共享 CI 镜像发布

Date: 2026-12-01. Branch/tool: `ci/images/build.sh`（本轮支持 `MARQDO_CI_ARCHIVE_SHA`
并在构建上下文内把 Dockerfile 的 CLI 版本重写为请求版本）。

## 1. 来源与身份

- CLI/Bundle 来源：Gitea Release `marqdo-cli v3.0.0-rc.6`，归档
  `marqdo-3.0.0-rc.6-x86_64-unknown-linux-gnu.tar.gz`，
  SHA-256 `8dc0b006302e03c23451b8ea9f8a0fcdae8bf67c80c546bee2434bf69755bfe3`
  （与 license/README/发布资产一致；构建中校验通过）。
- Preview web Tool：从本仓固定子模块 `extensions/web/preview` 的工作树打包
  （Preview `37cb3c2`，其 Cargo.lock Design rev `957d662`），不是第二份实现。
- Rust：`rustc 1.100.0`（本机 sysroot）+ `cargo-home` 缓存目录整体复制进 Rust 镜像。
- 平台：`linux/amd64`（Ubuntu 24.04，glibc 2.39）。

## 2. 已发布镜像（Gitea 容器仓库，immutable tag）

| 镜像 | digest | 大小 |
|---|---|---|
| `git.cflmy.cn/cflmy/marqdo-ci-shell:3.0.0-rc.6` | `sha256:17d418369f9a952a78a63ebb423a14799ddca096758468e05331019bda2bc5e9` | 687 MB |
| `git.cflmy.cn/cflmy/marqdo-ci-rust:3.0.0-rc.6` | `sha256:0211c15ceedb695dcbb7235b72fb9fede9ec0a10d67c2dc60da080417e6b667e` | 1.97 GB |
| `git.cflmy.cn/cflmy/marqdo-ci-web:3.0.0-rc.6` | `sha256:8f9fc04b59587f02026ca74198733b6c9ca0ac67660b331da0cebcc75764f9fd` | 2.04 GB |

匿名拉取已验证（空 `DOCKER_CONFIG` 下 `docker pull …:3.0.0-rc.6` 成功）；
推送使用本地环境 token 登录，凭据未写入镜像、仓库或本文。

## 3. 镜像内验证

```text
shell: MARQDO_CLI_VERSION=3.0.0-rc.6；marqdo --version = 3.0.0-rc.6；stdlib.json 存在
rust:  rustc 1.100.0 / cargo 1.100.0；rustfmt/clippy 可用
web:   node v18.19.1；marqdo --version = 3.0.0-rc.6；/ms-playwright/chromium-1148；
       MARQDO_WEB_TOOL_JSON 指向打包的 preview Tool
```

## 4. 边界

- 这些是 **CI 基础设施镜像**，不是产品发布；不创建 tag/Release。
- 镜像只含已发布 rc.6 CLI/Bundle 与固定的 Preview Tool，不含 `document.*`
  （该能力在 rc.6 之后的 CLI 候选 `afea4f9`），也不含 Bundle 0.3.0；相关候选
  lane 仍需单独候选镜像/发布流程。
- 3.0.0-rc.5 镜像保留不移动；消费者迁移通过各自仓库 PR 更新 image tag。
