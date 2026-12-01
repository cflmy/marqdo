# Web Design/Preview 配对晋升根 A2 候选

Date: 2026-11-30.
Root candidate: `codex/promote-web-pairing`.
Domain: `marqdo-ext-web` B2 `00008d4df9d53c9ace6308555725f38c5ff209d9`
（PR #17：Design `957d662` + Preview `37cb3c2` 配对，领域 CI 两阶段构建
候选 Preview Tool，新增真实浏览器 file:// 检查）。

## 1. 晋升内容

| 组件 | 旧 gitlink | 新 gitlink |
|---|---|---|
| extensions/web（domain） | `c62c83e8d2f427045a0461c048717c0e140585ec` | `00008d4df9d53c9ace6308555725f38c5ff209d9` |

层级证据（C2→B2→A2）：

- C2 Design `957d662`（web-design #17）：瞬时 CLI spawn 重试修复；24/24 tests、
  fmt/clippy、CI #18 success。
- C2 Preview `37cb3c2`（web-preview #12）：Preview 依赖/Cargo.lock 的 Design rev
  更新为 `957d662`；`scripts/ci.sh`（fmt/clippy/package/tool install/check/
  preview/handoff/remove）PASS；CI #17/#18 success。
- B2 ext-web `00008d4`（#17）：固定两条 C2；domain CI 两阶段（Rust 构建 pinned
  Preview Tool → Web 镜像 acceptance + 真实浏览器 file:// 检查）；pipeline
  #20/#21 success。
- 本地用 `marqdo-ci-web` 镜像 + 干净工作区副本复跑 domain acceptance：三个
  WEB-04 案例与生产 Express/Playwright e2e 全 PASS；身份行输出 CLI/Bundle/
  web Tool SHA-256。

## 2. 根候选校验

```text
python3 scripts/check-layout.py
python3 scripts/check-layout.py --checkouts        # 递归 design 957d662 / preview 37cb3c2
python3 scripts/check-repo-conventions.py
bash scripts/integration.sh                        # web domain gate + app gate
```

本候选树实测（Linux x86_64 / glibc 2.43，一次运行即通过）：

```text
python3 scripts/check-layout.py                         PASS
python3 scripts/check-layout.py --checkouts             PASS（design 957d662 / preview 37cb3c2）
python3 scripts/check-repo-conventions.py               PASS
bash scripts/integration.sh                             PASS
  candidate gate: web (domain integration) → PASS
  candidate gate: app-harness → PASS
  PASS: ecosystem candidate (single CLI/Worker/Bundle artifact, consumers green)
```

平台 CI（candidate+app）以根 PR 为准；本地 PASS 不替代平台 eco lane。Bundle 仍为
`marqdo-stdlib 0.3.0`（tree `sha256:4e47b0ff…`）。

## 3. 边界 / UNVERIFIED

- 领域 CI 镜像仍为 RC.5/Bundle 0.2.0；根候选为 rc.6 线 `afea4f9`/Bundle
  0.3.0。真正同一 CLI 版本的域-根组合需要 rc.6 镜像，保持 UNVERIFIED。
- 未创建 release/tag；未改 catalog/entry；错误依赖/断链/篡改负例由既有组件
  测试与 domain 案例覆盖，本轮未新增篡改型浏览器负例。
