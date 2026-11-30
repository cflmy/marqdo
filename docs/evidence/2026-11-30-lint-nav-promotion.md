# Lint 入口导航规则晋升（A2 候选）

Date: 2026-11-30.
Root candidate: `codex/promote-lint-nav`.
Component: `marqdo-lint` C2 `902b05e246c04e1b56e0028416c2080939656c04`
(PR #17, issue #13 §C).

## 1. 晋升内容

| 组件 | 旧 gitlink | 新 gitlink |
|---|---|---|
| lint | `a9c48ed65776343b55c4ef6acab9fff5d0f6dff2` | `902b05e246c04e1b56e0028416c2080939656c04` |

C2 证据：

- `MQD-NAV-001`（catalog 28，info）：`index.mq.md` 入口 import 的模块若正文
  没有导航链接 → 提示；非入口不检查。
- 只读公开 Analysis 3；3 个单测（无链接/有链接/非入口）；真实 Tool
  install→lint→remove 0 误报。
- 本地：fmt/clippy、69 tests、check-no-legacy、package-tool PASS。
- 平台 Woodpecker：PR #26 success。
- 组件证据：`docs/evidence/2026-11-30-lint-nav-rule.md`。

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
python3 scripts/check-layout.py --checkouts             PASS
python3 scripts/check-repo-conventions.py               PASS
bash scripts/integration.sh                             PASS
  PASS: ecosystem candidate (single CLI/Worker/Bundle artifact, consumers green)
```

平台 CI 以根 PR 为准；本地 PASS 不替代平台 eco lane。Bundle 仍为
`marqdo-stdlib 0.3.0`（tree `sha256:4e47b0ff…`）。

## 3. 边界

- 只更新 lint gitlink + 本文档；catalog/entry/其他组件不变；未创建 release。
- 规则为 info，不改变失败门槛；跨文档导航图全量与验证证据规则仍属 #13 后续。
- macOS/Windows、rc.6 官方归档消费仍 UNVERIFIED。
