# ext-ai 候选镜像 lane 固定（A2 候选）

Date: 2026-12-01. Root candidate: `codex/pin-ext-ai-candidate-lane`.

## 1. 固定内容

| 组件 | 旧 gitlink | 新 gitlink |
|---|---|---|
| extensions/ai | `efaa975b` | `b5d3803f1277bef879b7a2e88b894108e41a8e7f` |

组件内容（均为 CI/证据，不改产品代码/合同）：

- `.woodpecker/candidate.yml`：manual-only 候选镜像 lane（CLI `afea4f9` +
  官方 Bundle 0.3.0，镜像 digest `sha256:48b9a38f…`），跑默认 39 cases 与
  `document_cycle`（AI-U1/I08）；
- 默认 `ci.yml` 已迁移 rc.6 镜像（PR #9）；
- 证据：`docs/evidence/2026-12-01-candidate-image-platform-lane.md`。

## 2. 平台结果

- 合并 PR #10 后，manual pipeline **#22**（main `215aaf93`）：`candidate`
  workflow 与默认 `ci` workflow 均 **success**（39 cases + document_cycle）。
- 组件证据提交 `b5d3803` 因脚本失误**直接推送**到 ext-ai main；ext-ai push
  pipeline **#24 success**。该提交只新增证据文字，不改变代码/CI/gitlink 语义；
  本根 PR 对其进行 A2 审查与固定，未改写历史。流程偏离已记录，后续同一脚本
  修正为“先建分支、再 PR”。

## 3. 根候选校验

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
0.3.0（tree `sha256:4e47b0ff…`）。

## 4. 边界

- 候选镜像不是产品发布；未创建 tag/Release。
- 默认 CI 不依赖候选镜像；严格 JSON 切换仍待默认发布包含 Bundle 0.3.0。
- ext-ai 仍 catalog `planned`、无 entry。
