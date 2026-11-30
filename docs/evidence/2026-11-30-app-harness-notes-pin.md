# app-harness 更新说明展示固定（A2 候选）

Date: 2026-11-30.
Root candidate: `codex/pin-app-harness-notes`.
Component: `marqdo-app-harness` `28df81ee11d2dccc0a1a2606394c477ff7b09987`
(main；含 PR #20 #16 update notes 切片)。

## 1. 固定内容

| 组件 | 旧 gitlink | 新 gitlink |
|---|---|---|
| apps/harness | `eceb13a70a723d8623cbf7f4b1b6979bdc303680` | `28df81ee11d2dccc0a1a2606394c477ff7b09987` |

C2 证据：

- `mqdh update check` 展示可信 Gitea Release body 的发布说明（截断 8 KiB）、
  官方下载 URL、Release 页面、published 与 known limits；JSON 为
  `latest.notes`/`latest.release_url`。发布说明唯一来源是 Release body，
  不另建清单。
- 本地：updater tests 3/3、下游 node tests 77 pass/3 skipped、typecheck 5/5。
- 组件 CI：push #39 / PR #40 success。
- 证据：`docs/mqdh/evidence/2026-11-30-update-release-notes.md`。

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
  PASS: ecosystem candidate (single CLI/Worker/Bundle artifact, consumers green)
```

平台 CI（含 app 阶段）以根 PR 为准；本地 PASS 不替代平台 eco lane。Bundle 仍为
`marqdo-stdlib 0.3.0`（tree `sha256:4e47b0ff…`）。

## 3. 边界

- app-harness 为 active app：只更新 gitlink，未创建 release/tag，不改
  catalog/entry、其他组件。
- 完整生态最新版本聚合、E09 通知/对账、真实 Gitea/浏览器端到端仍未完成；
  `pnpm run doc-sync` 在下游基线失败，保持 UNVERIFIED。
- macOS/Windows、正式发行仍 UNVERIFIED。
