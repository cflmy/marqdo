# app-harness 产品入口固定（A2 候选）

Date: 2026-11-30.
Root candidate: `codex/pin-app-harness-entry`.
Component: `marqdo-app-harness` `6c84ad4f1d2be5fc344054c9be316d5d36d3c8f2`
(PR #17, issue #15 P1/P2).

## 1. 固定内容

| 组件 | 旧 gitlink | 新 gitlink |
|---|---|---|
| apps/harness | `2aab24cccf986141e0622d34391b9d012d8b9f98` | `6c84ad4f1d2be5fc344054c9be316d5d36d3c8f2` |

C2 证据：

- 新增产品级唯一 AI 可读入口 `docs/mqdh/index.mq.md`（定位/上游隔离/架构与
  能力地图/任务导航/关键不变量/真实验收入口），`docs/mqdh/README.md` 指向入口。
- 入口 39 个相对链接全部存在；下游 `node --test` 0 fail/2 skipped；
  pre-push typecheck PASS；组件 CI PR #31 success。
- 未改上游文件、未触发 `upstream-delta.md`；未新增文档系统/元数据语法。
- 组件证据：`docs/mqdh/evidence/2026-11-30-product-entry.md`。

## 2. 根候选校验

```text
python3 scripts/check-layout.py
python3 scripts/check-layout.py --checkouts
python3 scripts/check-repo-conventions.py
bash scripts/integration.sh        # 含 app:app-harness:scripts/ci.sh 阶段
```

本候选树实测（Linux x86_64 / glibc 2.43，一次运行即通过）：

```text
python3 scripts/check-layout.py                         PASS
python3 scripts/check-layout.py --checkouts             PASS
python3 scripts/check-repo-conventions.py               PASS
bash scripts/integration.sh                             PASS
  candidate gate: app-harness (apps/harness/scripts/ci.sh) → PASS
  PASS: ecosystem candidate (single CLI/Worker/Bundle artifact, consumers green)
```

平台 CI（含 app 阶段）以根 PR 为准；本地 PASS 不替代平台 eco lane。Bundle 仍为
`marqdo-stdlib 0.3.0`（tree `sha256:4e47b0ff…`）。

## 3. 边界

- app-harness 是 active app：本提交只更新其 gitlink 并通过组件 CI/根 app 阶段，
  未创建 release/tag；不改 catalog/entry、不改其他组件。
- 文档 gate（完整 `pnpm run doc-sync`）未在本地运行，保持 UNVERIFIED；#15 P3
  （消费 lint 仓库级规则）与 #16（反馈/版本检查）仍待。
- macOS/Windows、正式发行仍 UNVERIFIED。
