# 2026-11-30 P0 架构波次审计（根快照）

Date: 2026-11-30（最后更新于轮次收口）。范围：`marqdo#55`（AI 可读文档架构）与
`marqdo#56`（多平台构建、发布、验收与反馈）拆分的各仓子工单。本文是**只读审计
快照**：逐项给出真实 PR/SHA/证据路径与仍未满足项，不写未运行的 PASS，不替代
Gitea issue 状态（状态以 issue 为准）。

## A. 已交付并合并（A2 已固定或组件已合并）

| 子工单 | 仓库 | 交付 | 证据 |
|---|---|---|---|
| cli#25 | marqdo-cli | Analysis 3 / `marqdo.environment` v1 / document-structure 契约（早期已闭） | 根组合与 CLI 组件测试；见 `docs/evidence/` 早期记录 |
| cli#24 | marqdo-cli | 运行期 `document.outline`/`document.read`（同一 prepare 快照、exact span/digest、结构化失败） | `docs/evidence/2026-11-30-cli-document-read-promotion.md`；A2 已固定 `cli afea4f9` |
| Bundle 0.3.0 联动 | stdlib/data + cli + root | 显式 0.2.0→0.3.0、`json.严格解析` 进入默认 Bundle、CLI pin 同步、A2 固定 | `docs/evidence/2026-11-30-stdlib-bundle-0.3.0.md` |
| lint#13（部分） | marqdo-lint | `MQD-STRUCT-002`、`MQD-REL-002`、`MQD-NAV-001` 等规则；只读 Analysis 3 | `docs/evidence/2026-11-30-lint-p2-promotion.md`、`2026-11-30-lint-nav-promotion.md` |
| knowledge#14（P1–P3） | marqdo-knowledge | 候选 location/evidence、document role、固定 fixture 质量口径 | `docs/evidence/2026-11-30-knowledge-role-promotion.md`、`2026-11-30-knowledge-quality-promotion.md` |
| ext-ai AI-U1/I08 候选闭环 | marqdo-ext-ai | `document.outline`→`read`→classify→确定性计算→解释（候选 lane，默认 CI 分离） | `docs/evidence/2026-11-30-ext-ai-i08-pin.md`；组件证据在 ext-ai 仓 |
| app-harness#15（P1/P2） | marqdo-app-harness | 产品级 AI 可读入口、README 指针、STATUS S11、上游隔离 | `docs/evidence/2026-11-30-app-harness-entry-pin.md` |
| app-harness#16（部分） | marqdo-app-harness | `mqdh status` 只读生态版本视图；update check 展示发布说明/官方下载/known limits；status 持久化更新视图 | `docs/evidence/2026-11-30-app-harness-status-pin.md`、`2026-11-30-app-harness-notes-pin.md`、`2026-11-30-app-harness-status-update-pin.md` |
| ext-http#13/#11、#3 域测试 | marqdo-ext-http | 字节预算修复、真实 HTTP-over-TCP loopback 领域测试（两请求、非 ASCII、请求记录） | ext-http 仓 `docs/evidence-2026-11-30-*.md`；根固定 `bc5db3b` |
| web-design 稳定性 | marqdo-web-design | 瞬时 CLI spawn 重试修复；24/24 tests | 组件 `docs/evidence/2026-11-30-cli-spawn-flake.md` |
| Web Design/Preview 配对 + 浏览器证据 | marqdo-ext-web（domain） | Design `957d662` + Preview `37cb3c2`；领域两阶段构建候选 Tool；真实浏览器 file:// 检查 | `docs/evidence/2026-11-30-web-pairing-promotion.md`；根固定 `extensions/web 00008d4` |

## B. 仍未满足 / 部分完成（issue 仍 open，附阻塞）

| 子工单 | 现状 | 阻塞/缺口 |
|---|---|---|
| cli#26 | P1（发行证据/诊断导出）已具备；P2/P3 未完成 | 需要 Windows/macOS 原生 runner、WASM/strict VM/性能环境；当前仅 Linux x86_64 真实 lane |
| cli#13 | 引擎/宿主边界收敛与契约已存在；M4 未完成 | native/strict/WASM/perf 通道受环境限制 |
| lint#13 | P2 规则已交付；跨文档导航图/验证证据类规则未完成 | 仍 open；后续规则设计需避免启发式误报 |
| lint#14 | 发布边界/文档已就绪；正式 Release 资产未创建 | 需维护者批准与发布环境；本会话禁止自动 tag/release |
| knowledge#13 | 索引/资产验证与证据已有；正式发行证据未闭环 | 同发布审批；更大语料性能/语义指标未测 |
| knowledge#14 | P1–P3 已交付；与 `marqdo#55 §15` AI 冷启动任务集联动未执行 | 需跨仓 AI 场景与真实模型；当前 UNVERIFIED |
| view#19 | 组件已实现、CI 绿；`--embed` 正式 Release 验收未完成 | 需维护者发布与正式 tag 资产；P09 View 导出合同缺口仍记录 |
| prove#9 / prove#8 | 打包/重放边界文档与部分实现存在；Lean 证书 e2e 未完成 | 环境无 Lean 后端；不伪造证明 PASS |
| ext-ai#2/#3/#4 | 上下文边界合同、AI-U1/I08 候选闭环、真实模型 smoke 已做；完整真实模型矩阵/AI-U2b 切换未完成 | 默认 CI 镜像无 `document.*`（候选 lane 与默认 CI 分离）；严格 JSON 切换待正式 Bundle/镜像 |
| ext-web#15 | 同候选 Design/Preview 配对 + 真实浏览器 file:// 三个案例 + 生产 e2e 已做；`rc.6` 域层组合未验证 | 领域 CI 镜像仍 RC.5/Bundle 0.2.0；无 rc.6 镜像；错配/篡改型浏览器负例未新增 |
| ext-http#3 | 真实 loopback 领域测试已交付并进组件 CI | 仍需根 explicit-package 门禁在“扩展激活/根组合固定后”复跑；本会话只固定 planned gitlink |
| app-harness#16 | 版本视图/更新说明/持久化更新视图切片已交付 | 反馈入口真实 Gitea 端到端（真实 token/权限错误/附件/离线恢复）、E09 通知对账、完整生态最新版本聚合未完成 |
| app-harness#15 | 入口 + 上游隔离交付；P3（消费 lint 仓库级规则进 CI）未接 | lint 正式 release（含新规则）尚不存在；不建第二套检查器 |
| app-harness#2 | 多平台安装包/签名更新未完成 | macOS/Windows 构建与签名环境、发布审批 |
| root#57 | 真实模型受保护工作流未完成 | 需真实密钥、固定 SHA、脱敏证据与受保护 runner；本会话未伪造 |
| root#55/#56 | 总工单；子工单状态如上 | 以各子工单为准，不因本文而关闭 |

## C. 明确 UNVERIFIED（本波次未运行或环境不具备）

- Windows/macOS 原生构建、安装、签名与公证；WASM/strict VM/性能门禁。
- 正式 tag/Release/发布资产（所有仓库）；本波次未创建任何 release/tag。
- 真实 Gitea 反馈提交端到端（真实 token/权限/附件/离线恢复）与 E09 通知对账。
- 完整 `pnpm run doc-sync`：下游 fork 基线既有文档缺双语/换行规范，失败集合包含既有
  `docs/mqdh/` 文档；入口本身 wrap 已清理，但整仓 gate 未通过。
- 领域 CI 与根候选“同一 CLI 版本”组合：域镜像 RC.5/0.2.0，根候选 rc.6 线/0.3.0。
- ext-ai 完整真实模型矩阵、AI-U2b 严格 JSON 切换（默认镜像无新 Bundle）。
- 生产语料检索质量、真实 `--embed` 正式发行验收、Lean 证明 e2e。
- web-design `detects_a_changed_source_digest_during_one_load` 的瞬时
  `web.engine.cli_missing`：已加有界重试，但未稳定复现根因；后续若再现，诊断含
  CLI 路径与 OS 错误。

## D. 根固定组合（本审计时刻，按 gitlink 事实）

- `apps/harness 7e2f1ac`（status update view）
- `cli afea4f9`（document.outline/read）
- `extensions/ai dfaa07e`（AI-U1/I08 候选）
- `extensions/http bc5db3b`（字节预算 + loopback 测试）
- `extensions/web 00008d4`（Design/Preview 配对 + 浏览器证据）
- `tools/knowledge 497e4b9`（role + 质量口径）
- `tools/lint 902b05e`（P2 规则 + NAV-001）
- `stdlib/data 250633f` + Bundle `marqdo-stdlib 0.3.0`（tree `sha256:4e47b0ff…`）

对应晋升证据见同目录 `2026-11-30-*.md`；根平台流水线在各 PR 记录（candidate+app）。

## E. 声明

- 本波次未创建 tag/Release，未伪造 PASS/entry/发布资产；planned 组件只固定真实开发
  gitlink，不计完成率。
- 真实模型凭据只来自本地环境文件，仓库/日志/证据未包含凭据值。
- 本文只记录审计时刻事实；issue 状态、发布审批与平台矩阵更新后应同步复核。
