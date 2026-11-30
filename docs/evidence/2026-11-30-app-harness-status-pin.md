# app-harness 状态视图与入口补丁固定（A2 候选）

Date: 2026-11-30.
Root candidate: `codex/pin-app-harness-status`.
Component: `marqdo-app-harness` `eceb13a70a723d8623cbf7f4b1b6979bdc303680`
(main；含 PR #18 #15 格式补丁与 PR #19 #16 status 切片)。

## 1. 固定内容

| 组件 | 旧 gitlink | 新 gitlink |
|---|---|---|
| apps/harness | `6c84ad4f1d2be5fc344054c9be316d5d36d3c8f2` | `eceb13a70a723d8623cbf7f4b1b6979bdc303680` |

C2 证据：

- PR #18：入口/证据/README 一行一段；STATUS 新增 S11（入口 PASS（本仓），
  文档 gate 基线失败保持 UNVERIFIED）。
- PR #19：只读 `mqdh status [--json]` 生态版本视图（app/平台/Node/运行时/
  Bundle/tools/market/knowledge/privacy），JSON schema `marqdo.mqdh.status`；
  下游 node tests 77 pass/3 skipped，typecheck 5/5 PASS。
- 组件 CI：push #33/#34（PR #18）、push #36/#37（PR #19）success。
- 证据：`docs/mqdh/evidence/2026-11-30-product-entry.md`、
  `docs/mqdh/evidence/2026-11-30-status-command.md`。

## 2. 根候选校验

```text
python3 scripts/check-layout.py
python3 scripts/check-layout.py --checkouts
python3 scripts/check-repo-conventions.py
bash scripts/integration.sh        # 含 app:app-harness:scripts/ci.sh 候选 gate
```

本候选树实测（Linux x86_64 / glibc 2.43，一次运行即通过）：

```text
python3 scripts/check-layout.py                         PASS
python3 scripts/check-layout.py --checkouts             PASS
python3 scripts/check-repo-conventions.py               PASS
bash scripts/integration.sh                             PASS
  candidate gate: app-harness (apps/harness/scripts/ci.sh) → PASS
  candidate gate: web (extensions/web/scripts/domain-acceptance.sh) → PASS
  PASS: ecosystem candidate (single CLI/Worker/Bundle artifact, consumers green)
```

平台 CI（含 app 阶段）以根 PR 为准；本地 PASS 不替代平台 eco lane。Bundle 仍为
`marqdo-stdlib 0.3.0`（tree `sha256:4e47b0ff…`）。

## 3. 边界

- app-harness 为 active app：只更新 gitlink 并通过组件/根 app 阶段；未创建
  release/tag，不改 catalog/entry、其他组件。
- `#16` 完整「最新版本/发布说明/官方下载/兼容限制」聚合、真实 Gitea 反馈提交
  端到端仍未完成；完整 `pnpm run doc-sync` 在下游基线失败，保持 UNVERIFIED。
- macOS/Windows、正式发行仍 UNVERIFIED。
