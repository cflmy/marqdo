# 根 main 最终本地复核（2026-12-01）

Date: 2026-12-01.
Root commit: `fda5d3294037c2097b39c36533fffa68838341f3`（main，含 P0 审计）。

## 1. 固定组合（递归 checkout 实测）

```text
apps/harness     7e2f1ac325382604dad699336cc1cec26f4336ee
cli              afea4f947473ae4cd5688e53a6545cce7f327b2f
extensions/ai    dfaa07e23088277efb9342db06ddba92a8d8b0ec
extensions/http  bc5db3bdc8680776f03d089ad6648220a6ccd1c8
extensions/web   00008d4df9d53c9ace6308555725f38c5ff209d9
tools/knowledge  497e4b91985d6bb11f2a0827363a7aeab0c9a606
tools/lint       902b05e246c04e1b56e0028416c2080939656c04
stdlib/data      250633fdca18d8f7d5968561c8dfb51eaeb1ceac
Bundle           marqdo-stdlib 0.3.0，tree sha256:4e47b0ff…（scripts/build-stdlib.py）
```

## 2. 本地复核结果（Linux x86_64 / glibc 2.43）

```text
python3 scripts/check-layout.py                         PASS
python3 scripts/check-layout.py --checkouts             PASS（递归子模块）
python3 scripts/check-repo-conventions.py               PASS
python3 -m unittest discover -s tests/integration       PASS
bash scripts/integration.sh                             PASS
  smoke: verified stdlib 0.3.0 tree=sha256:4e47b0ff…
  PASS: ecosystem candidate (single CLI/Worker/Bundle artifact, consumers green)
```

同一 commit 的根推送 pipeline 已由平台记录（各 A2 PR 的 candidate+app 阶段）；
本次复核在 **精确 main commit** 上重跑，确认本地组合未回退。

## 3. 边界

- 本地 PASS 不替代平台 CI；平台结果以各 PR/流水线记录为准。
- 未创建 release/tag；原生 Windows/macOS、正式发行、真实 Gitea 反馈 E2E、
  doc-sync 整仓门禁等仍 UNVERIFIED（见 `2026-11-30-p0-wave-audit.md`）。
