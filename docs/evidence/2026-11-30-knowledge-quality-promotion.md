# Knowledge 首轮质量口径晋升（A2 候选）

Date: 2026-11-30.
Root candidate: `codex/promote-knowledge-quality`.
Component: `marqdo-knowledge` C2 `497e4b91985d6bb11f2a0827363a7aeab0c9a606`
(PR #17, issue #14 P3).

## 1. 晋升内容

| 组件 | 旧 gitlink | 新 gitlink |
|---|---|---|
| knowledge | `90d5d3d2fb11f598c898ed536b86e6d064d0b878` | `497e4b91985d6bb11f2a0827363a7aeab0c9a606` |

C2 证据：

- `tests/quality.rs` 固定 5 文档 fixture 首轮口：hit@1 5/5、hit@3 5/5、
  MRR 1.0、navigation role `index`、stale 拒绝/snapshot 标记 PASS；输出
  `QUALITY_METRICS {json}` 供 CI 日志归档。
- `docs/QUALITY.md` 明示非生产基准，不宣称召回/延迟/RSS 门槛。
- 本地：fmt/clippy、workspace **142 passed**；组件 CI PR #48 success。
- 组件证据：`docs/evidence/2026-11-30-quality-first-round.md`。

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
  smoke: verified stdlib 0.3.0 tree=sha256:4e47b0ff… files=18
  PASS: ecosystem candidate (single CLI/Worker/Bundle artifact, consumers green)
```

平台 CI 以根 PR 为准；本地 PASS 不替代平台 eco lane。

## 3. 边界

- 只更新 knowledge gitlink + 本文档；catalog/entry/其他组件不变；未创建 release。
- 质量数字只对固定 fixture 生效；生产语料/真实语义/性能指标仍 UNVERIFIED。
- macOS/Windows、rc.6 官方归档消费仍 UNVERIFIED。
