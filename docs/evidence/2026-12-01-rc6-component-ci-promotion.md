# 组件 CI 迁移 rc.6 镜像后的根 gitlink 固定

Date: 2026-12-01. Root candidate: `codex/pin-rc6-components`.

## 1. 背景

共享 CI 镜像 `marqdo-ci-shell/rust/web:3.0.0-rc.6` 已发布（见
`docs/evidence/2026-12-01-ci-images-rc6.md`）。各组件在独立 PR 中把
`.woodpecker` 的镜像引用迁移到 rc.6（含不可变 digest），app-harness 另含真实
Gitea 反馈提交证据，view 另含浏览器套件改用完整 Chromium channel。本 PR 把这些
已合并的组件提交固定到根 gitlink；产品语义与已验收版本一致，只包含 CI 配置、
测试与证据变更。

## 2. 固定的组件提交

| 组件 | 新 gitlink |
|---|---|
| apps/harness | `73e4f6e57d` |
| extensions/ai | `efaa975` |
| extensions/archive | `6ce22ee` |
| extensions/http | `8f8ad5c` |
| extensions/regex | `d5694cd` |
| tools/knowledge | `e95015e` |
| tools/lint | `9ae7266` |
| tools/prove | `da39908` |
| tools/view | `1749302` |
| stdlib/text | `cf359b9` |
| stdlib/collections | `3c93856` |
| stdlib/data | `bcaa3b3` |
| stdlib/io | `eb6432f` |
| stdlib/fs | `91a4f8e` |
| stdlib/system | `a202a89` |

未变：`cli afea4f9`、`extensions/web 2c07976`（domain 已在 PR #79 固定）。

## 3. 各组件验证（真实）

- 每个组件 PR 的 Woodpecker push/pull_request pipeline 在 rc.6 镜像下 success
  （lint/knowledge/view/prove、六个 stdlib、ext-http/regex/archive/ai 等）。
- view：在 `marqdo-ci-web:3.0.0-rc.6` 内本机复跑 reader/embedded/complete-reader
  + export 浏览器套件 PASS（rc.6 CLI 身份 `4f12e6b8…`）。
- app-harness：真实 Gitea 反馈提交/去重/404/离线入队证据见
  `apps/harness/docs/mqdh/evidence/2026-12-01-feedback-real-gitea-e2e.md`。

## 4. 根候选校验

```text
python3 scripts/check-layout.py
python3 scripts/check-layout.py --checkouts
python3 scripts/check-repo-conventions.py
bash scripts/integration.sh
```

本候选树实测（Linux x86_64 / glibc 2.43，一次运行即通过）：

```text
python3 scripts/check-layout.py                         PASS
python3 scripts/check-layout.py --checkouts             PASS
python3 scripts/check-repo-conventions.py               PASS
bash scripts/integration.sh                             PASS
  PASS: ecosystem candidate (single CLI/Worker/Bundle artifact, consumers green)
```

平台 CI（candidate+app）以根 PR 为准；本地 PASS 不替代平台 eco lane。Bundle 仍为
`marqdo-stdlib 0.3.0`。仅 CI/测试/证据变更，产品门禁结果不变。

## 5. 边界

- 未创建 tag/Release；rc.6 镜像仍不含 `document.*`/Bundle 0.3.0。
- 组件产品代码未变；本提交只是把已合并的 CI 配置/测试/证据提交纳入根跟踪。
