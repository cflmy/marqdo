# Web 领域 B2 晋升根 A2 候选

Date: 2026-11-30.
Root candidate: `codex/promote-web-b2`.
Domain: `marqdo-ext-web` B2 `c62c83e8d2f427045a0461c048717c0e140585ec`
（PR #16：domain design gitlink → `957d662`，WEB-01 spawn 重试修复）。

## 1. 晋升内容

| 组件 | 旧 gitlink | 新 gitlink |
|---|---|---|
| extensions/web（domain） | `651b344ccb1112149e51da0658cd7626a28e9069` | `c62c83e8d2f427045a0461c048717c0e140585ec` |

层级证据（C2→B2→A2）：

- C2 `marqdo-web-design 957d662`（PR #17）：`analysis.rs` 对瞬时 CLI spawn
  `EAGAIN/EINTR` 有界重试；24/24 tests、fmt/clippy、组件 CI #18 success。
- B2 `marqdo-ext-web c62c83e`（PR #16）：领域 design gitlink 固定上述提交；
  components.toml/preview 不变；domain pipeline #15/#16 success（WEB-04 真实
  Preview Tool/生产交付/Playwright 域验收）。
- 本地 WEB-00 risk probe PASS；完整 WEB-04 未在本地重跑，以平台 domain
  pipeline 为准。

## 2. 根候选校验

```text
python3 scripts/check-layout.py
python3 scripts/check-layout.py --checkouts        # 递归子模块（design 957d662）
python3 scripts/check-repo-conventions.py
bash scripts/integration.sh                        # 含 web domain gate + app gate
```

本候选树实测（Linux x86_64 / glibc 2.43，一次运行即通过）：

```text
python3 scripts/check-layout.py                         PASS
python3 scripts/check-layout.py --checkouts             PASS（含 design 957d662 递归）
python3 scripts/check-repo-conventions.py               PASS
bash scripts/integration.sh                             PASS
  candidate gate: web (domain-acceptance.sh) → PASS
  candidate gate: app-harness → PASS
  PASS: ecosystem candidate (single CLI/Worker/Bundle artifact, consumers green)
```

平台 CI（candidate+app）以根 PR 为准；本地 PASS 不替代平台 eco lane。Bundle 仍为
`marqdo-stdlib 0.3.0`（tree `sha256:4e47b0ff…`）。

## 3. 边界

- 只更新 ext-web 领域 gitlink + 本文档；catalog/entry/其他组件不变；未创建
  release/tag。
- 该修复只消除瞬时 spawn 误报；若真实 CLI 缺失/失败仍立即报错。
- macOS/Windows、正式发行、其他 UNVERIFIED 项不受本提交影响。
