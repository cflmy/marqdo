# app-harness 状态更新视图固定（A2 候选）

Date: 2026-11-30.
Root candidate: `codex/pin-app-harness-status-update`.
Component: `marqdo-app-harness` `7e2f1ac325382604dad699336cc1cec26f4336ee`
(PR #21, issue #16 slice)。

## 1. 固定内容

| 组件 | 旧 gitlink | 新 gitlink |
|---|---|---|
| apps/harness | `28df81ee11d2dccc0a1a2606394c477ff7b09987` | `7e2f1ac325382604dad699336cc1cec26f4336ee` |

C2 证据：

- `mqdh status [--json]` 增加只读持久化更新视图（channel、上次检查、
  可更新、最新候选、最后错误），从本地 `update.json` 读取，不触网；显式
  `mqdh update check` 仍是唯一刷新入口。
- 本地：typecheck 5/5、cli test 6 pass、全部下游 node tests 77 pass/3 skipped。
- 组件 CI：push #42 / PR #43 success。
- 证据：`docs/mqdh/evidence/2026-11-30-status-update-view.md`。

## 2. 根候选校验

```text
python3 scripts/check-layout.py
python3 scripts/check-layout.py --checkouts
python3 scripts/check-repo-conventions.py
bash scripts/integration.sh        # 含 app-harness + web candidate gate
```

本候选树实测（Linux x86_64 / glibc 2.43，一次运行即通过）：

```text
python3 scripts/check-layout.py                         PASS
python3 scripts/check-layout.py --checkouts             PASS
python3 scripts/check-repo-conventions.py               PASS
bash scripts/integration.sh                             PASS
  candidate gate: app-harness → PASS
  PASS: ecosystem candidate (single CLI/Worker/Bundle artifact, consumers green)
```

平台 CI（含 app 阶段）以根 PR 为准；本地 PASS 不替代平台 eco lane。Bundle 仍为
`marqdo-stdlib 0.3.0`。

## 3. 边界

- active app：只更新 gitlink，未创建 release/tag，不改 catalog/entry、其他组件。
- 不刷新/不提示/不下载/不安装；E09 通知/对账、真实 Gitea 反馈 E2E、完整
  doc-sync、macOS/Windows、正式发行仍 UNVERIFIED。
