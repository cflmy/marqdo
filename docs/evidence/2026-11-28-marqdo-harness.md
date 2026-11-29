# Marqdo Harness 根消费者验收证据（2026-11-28）

本文件记录主仓库对 `marqdo-app-harness` 的接入证据。应用自身状态与未验证范围以
`apps/harness/docs/mqdh/STATUS.md` 为准；本文件不重复、也不改写那些结论。

## 身份

| 对象 | 身份 |
| --- | --- |
| 主仓库候选 | 本提交（`git rev-parse HEAD`） |
| 应用 gitlink | `apps/harness` → `8b7b56e9830a227b492d4052be3fd12b4240be05`（M7 egress/bootstrap/diagnostics/distribution） |
| 应用 origin | `https://git.cflmy.cn/cflmy/marqdo-app-harness.git` |
| DSH 上游 | `4b399c39a6d1479cd84ca591b4d7c88e24d38a96`（`dsh-v0.2.3-alpha.2`） |
| CLI gitlink | `63776735e924ade279cdf59d5c733dc24bfdabbb`（`v3.0.0-rc.6`） |
| CLI 资产 | sha256 `8dc0b006302e03c23451b8ea9f8a0fcdae8bf67c80c546bee2434bf69755bfe3` |
| Std Bundle | tree digest `sha256:db905508dde89763b9d43b47fc5d52c6a1d5445a91f3c86a550ced43e8aac9d7` |

## 根治理校验

| 命令 | 结果 |
| --- | --- |
| `python3 scripts/check-layout.py` | 通过；`app-harness apps/harness 8b7b56e9... active` |
| `python3 -m unittest tests.integration.test_layout` | 60 tests PASS；含 app 路径/远端/前缀/release/嵌套/依赖方向负例 |
| `python3 scripts/check-repo-conventions.py` | PASS（38 components）；应用 README/AGENTS/entry 真实存在 |

## 组合调度

- `scripts/integration.sh` 的 active entry 分派对 `app:app-harness:scripts/ci.sh` 使用独立 `app` gate。
- Rust candidate lane 仍只构建一个 CLI/Worker/Bundle 制品，并在安装后写出稳定的
  `.integration-work/app-candidate.json`：归档 SHA-256、CLI source SHA、Bundle digest、
  安装目录、CLI 绝对路径与应用 gitlink。
- `.woodpecker/eco.yml` 增加专用 Node lane（`node:24.22.3-bookworm`），消费同一
  candidate manifest，`pnpm install --frozen-lockfile && pnpm run build` 后运行
  `apps/harness/scripts/ci.sh`；Rust lane 不安装 Node/Electron。
- 未知 active entry 仍以非零退出失败，不静默跳过；应用为 `release = "optional"`，
  其失败不阻断合法 CLI 基础发行，但包含 app 的根候选会如实记录失败。

## 应用侧已复核证据

证据全文见 `apps/harness/docs/mqdh/evidence/`。

- 上游基线 `pnpm install --frozen-lockfile` 与 `pnpm run build`：10/10 gates PASS。
- 下游 61 项测试：59 PASS、2 项真实网络测试在 `MQDH_TEST_INSTALL=1` 下单独运行；rc.5→rc.6→回退在 CI 通过，真实 Bootstrap 在 glibc 2.43 本机 PASS，CI bookworm glibc 2.36 按 CLI 合同跳过。
- 首次启动：真实 rc.6 + knowledge beta.3 + view 0.3.0；check/call 值 120；知识 compile/query hits=3；二次启动只复用（约 0.2 s）。
- 网络出口：单一 `EgressClient`；代理/镜像/离线/重定向/私网/metadata/摘要负例由 `tests/network.test.ts` 覆盖；产品源码无散落 `fetch`（CI gate）。
- 诊断：本地脱敏报告 + 显式确认；本地 Gitea 替身覆盖 Issue/评论/附件/去重/限额；另外用真实 `mqdh report submit` 在应用仓创建验收 Issue #10 并关闭，证明真实 Gitea 路径与默认脱敏。
- 生态目录：固定顺序 Runtime/Tool/Std/Ext/Knowledge；打开只读，受信任 Runtime/Tool 候选可显式安装，项目锁检查显式调用 CLI；Std 只随 Bundle，Ext 只走项目工作流，无第三方市场/任意 URL。真实浏览器/主题验收仍未运行。
- 真实 CLI 执行 factorial `n=5` → `{"type":"int","decimal":"120"}`；除零 → `failed`；摘要不符 → `incomplete`。
- 真实 `marqdo-knowledge` 编译/查询：`mode=compiled`，命中带精确源路径、摘要、span 与通道。
- `/mqdh` 页面与 API：200；cross-site / 错误 Host / 不匹配 Origin → 403。
- `scripts/package.sh`：预构建归档 + 内置 Node + `install.sh` 冷安装 PASS（782,584,384 bytes，sha256 `9422b6d9fea83b0dec2f1b4cc8c8b2cf8681d498a61d22261d8f1c514d07a08e`；`mqdh --version`、`doctor --json`、`--dump-config` 通过）；未发布、未签名。

## CI 实跑

- 父仓 PR#48 的 Woodpecker pipeline 已真实运行：首次 candidate 失败于 app-candidate manifest 把摘要字符串误转为 `Path`，修复后 pipeline #183 的 candidate 与 app lane 均成功（https://ci.cflmy.cn/repos/6/pipeline/183/1）。
- 应用独立 CI：pipeline #2（`ee482a2`）install/build/test PASS；重命名提交 `9b6acf0` 的 pipeline #3 同样 install/build/test PASS（https://ci.cflmy.cn/repos/21/pipeline/3/1）。

## 上游 reconcile（app-harness#6）

`cflmy/marqdo-app-harness#6` 的消费基线为 `9b6acf05`，候选为 CLI `v3.0.0-rc.6`。本应用的 Bootstrap 已真实发现、校验并安装该候选（资产 sha256 `8dc0b006...`、source `63776735...`、Bundle `db905508...`），因此该工单不需要新的应用侧代码；它保持 `waiting-for-dependencies`，由 reconcile 流程在依赖满足后更新基线。

## 后续事项（app-harness#1）

真实模型 A/B、浏览器自动化、会话级环境固定（E07）、通知/对账（E09）、View 结果绑定导出（P09）、Ext 锁负例（E04）、第二台干净主机/签名（S08/S09）仍未完成；首次启动、网络出口、诊断与应用发行/更新已在本轮交付，未验证部分继续按 STATUS 的 PARTIAL/UNVERIFIED 跟踪。

## UNVERIFIED

- M7 应用提交 `8b7b56e9` 未推送到应用远端，也未运行新的父仓 candidate pipeline；应用 `scripts/ci.sh` 已在本地真实通过，归档由实现提交 `5f56c234` 构建，后续提交只改 CI/文档。
- 真实模型两轮任务（任务 A/B）未运行：本机没有模型凭据，没有用 fixture 冒充。
- 浏览器自动化未运行；页面与 API 通过真实 HTTP 请求验证。
- 上游同步演练未运行：镜像 HEAD 等于基线，没有更新的提交。
- 候选归档未签名，未在第二台干净主机或更低 glibc 上冷安装。
