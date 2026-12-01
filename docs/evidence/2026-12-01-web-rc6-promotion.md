# Web 领域 rc.6 CI 组合晋升根 A2 候选

Date: 2026-12-01.
Root candidate: `codex/ci-images-rc6`.
Domain: `marqdo-ext-web` `2c0797633c5f77bc71e8d63024a40c9d9d2b0eb3`
（PR #18：域 CI 迁移到 rc.6 镜像并完成同版本域验收）。

## 1. 晋升内容

| 组件 | 旧 gitlink | 新 gitlink |
|---|---|---|
| extensions/web（domain） | `00008d4df9d53c9ace6308555725f38c5ff209d9` | `2c0797633c5f77bc71e8d63024a40c9d9d2b0eb3` |

层级证据：

- 根 `ci/images/build.sh` 支持 `MARQDO_CI_ARCHIVE_SHA` 并在构建上下文重写版本；
  从官方 `v3.0.0-rc.6` 归档（SHA-256 `8dc0b006…`）构建并发布
  `marqdo-ci-shell/rust/web:3.0.0-rc.6`（digest 见
  `docs/evidence/2026-12-01-ci-images-rc6.md`，匿名拉取验证）。
- 域 `.woodpecker/ci.yml` 两阶段镜像更新为 rc.6；Preview Tool 始终由固定的
  preview 子模块构建（Design `957d662`、Preview `37cb3c2`）。
- 平台 domain pipeline #23/#24 **success**；本机 docker rc.6 复跑同样 PASS：
  `cli=4f12e6b8…`、`bundle=0.2.0 tree=sha256:db905508…`、`web_tool=6b711c08…`，
  三案例 check/preview/handoff + 浏览器 file:// 检查 + 生产 Express/Playwright e2e。
- 域证据：`extensions/web/docs/evidence/2026-12-01-rc6-domain-images.md`。

## 2. 根候选校验

```text
python3 scripts/check-layout.py
python3 scripts/check-layout.py --checkouts
python3 scripts/check-repo-conventions.py
bash scripts/integration.sh
```

本候选树实测（Linux x86_64 / glibc 2.43，一次运行即通过）：

```text
python3 scripts/check-layout.py                         PASS
python3 scripts/check-layout.py --checkouts             PASS（design 957d662 / preview 37cb3c2）
python3 scripts/check-repo-conventions.py               PASS
bash scripts/integration.sh                             PASS
  candidate gate: web → PASS；app-harness → PASS
  PASS: ecosystem candidate (single CLI/Worker/Bundle artifact, consumers green)
```

平台 CI（candidate+app）以根 PR 为准；本地 PASS 不替代平台 eco lane。Bundle 仍为
`marqdo-stdlib 0.3.0`（根候选链路，与域 rc.6/0.2.0 身份分别记录）。

## 3. 边界

- CI 镜像属于基础设施，不是产品发布；未创建 tag/Release。
- 根候选链路仍用 afea4f9/0.3.0；域 rc.6 组合用官方 rc.6/0.2.0，两者身份分别
  记录，不混用；`document.*`/Bundle 0.3.0 的 rc.6 镜像仍不存在。
- 未改 components.toml/entry/作者合同。
