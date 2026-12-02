# 接受记录：首个公共预发布 Marqdo 基础发行 `3.0.0-rc.7`（Linux x86_64）

> **时间线说明（2026-12-02 晚更新）**：本文件记录 rc.7 接受当时的真实状态，其中
> §5/§6 关于“MQDH 与官网生产托管不属于本次范围”的表述**只代表当时快照**。其后
> MQDH `0.1.0-beta.1` 已发布并由根接受（`mqdh-linux-x86_64-0.1.0-beta.1.json`），
> 官网 `/data/` 已随站点生产部署。当前唯一发行事实以根 Release
> [`v3.0.0-beta.2`](https://git.cflmy.cn/cflmy/marqdo/releases/tag/v3.0.0-beta.2)
> 的 revision 1 投影与 `docs/release-acceptance/` 为准；rc.7 本身的 tag/SHA/资产
> 摘要/CI 身份不变。

Date: 2026-12-02.
责任仓库: `cflmy/marqdo-cli`（组件 `cli`），主仓库负责组合接受与公开发行投影。
父工单: [marqdo#85](https://git.cflmy.cn/cflmy/marqdo/issues/85)。
政策: [`docs/RELEASE-POLICY.md`](../RELEASE-POLICY.md)。

## 1. 决定

接受 `marqdo` 基础产品在 **Linux x86_64 / glibc ≥ 2.39** 上的
`v3.0.0-rc.7` 预发布作为**首个公共预发布推荐组合**，渠道为 **RC**（真实版本
字符串即渠道，不冒充 Beta/Stable）。Windows/macOS、MQDH/AI 与官网生产托管
不属于本次接受范围，各自保留真实状态与独立工单。

本次接受的证据使用**真实 Gitea 发布资产 + 同 SHA Woodpecker 流水线 + 本地
实际归档门禁**；未执行项在 §6 明确记录为 `UNVERIFIED`/`UNSUPPORTED`。

## 2. 发行身份

| 对象 | 身份 |
| --- | --- |
| CLI tag / 源提交 | `v3.0.0-rc.7` → `63562d8ff5b40334366761ff4d3644d0dd5b458d` |
| 依赖输入根提交 | `857914a88d720fcb4a2bad8cee7ddec99e2ed420`（Bundle 0.3.0 生产者提交） |
| 同 SHA CI | Woodpecker `cflmy/marqdo-cli` pipeline **#176**，`push`，全部步骤 success |
| 归档 | `marqdo-3.0.0-rc.7-x86_64-unknown-linux-gnu.tar.gz`，4,927,204 bytes，sha256 `10714820c9620b1b7b0da59e8d3930fc71b769a722aa80ede6fa889659de4613` |
| 校验文件 | `...tar.gz.sha256`，116 bytes，sha256 `204e08078d08b582b1ef5ba1aa145c02c8ac480cecf1b334fbdb752fc71c35ff` |
| 发行索引 | `release-evidence.json`，1,417 bytes，sha256 `9d294608e55de814863b6b547c5b40f61a1cbffe1ccda853c80b0cbb06483580` |
| 平台 | Linux x86_64，glibc 2.39 baseline（归档只在 Ubuntu 24.04 容器验收） |
| Bundle | `marqdo-stdlib@0.3.0`，tree `sha256:4e47b0ff…`，aliases `sha256:5f513c0f…` |

发行索引记录的六个 Bundle 组件源提交与根 gitlink **逐项一致**：
`std-collections 3c93856` · `std-data bcaa3b3` · `std-fs 91a4f8e` ·
`std-io eb6432f` · `std-system a202a89` · `std-text cf359b9`。
rc.6 的“发行依赖与根 gitlink 不一致”阻塞在本候选消除。

## 3. 已真实执行并通过的门禁

| 门禁 | 结果 | 证据 |
| --- | --- | --- |
| 同 SHA Woodpecker `main`（contract/test/independent-build/minimum-rust/build） | PASS | [pipeline #176](https://ci.cflmy.cn/repos/1/pipeline/176)，commit `63562d8` |
| 本地 `cargo fmt --all -- --check` | PASS | 构建容器（rust 1.100.0，`rust:1.100-bookworm` 同代镜像） |
| 本地 `cargo clippy --workspace --all-targets -- -D warnings` | PASS | 同上 |
| 本地 `cargo build --release --locked -p marqdo-cli -p marqdo-provider-worker` | PASS | `MARQDO_BUILD_SOURCE_SHA=63562d8…`，10.07s |
| 确定性归档（同输入连续两次 `package.py`） | PASS | 两次花字节一致，sha256 `10714820…` |
| 归档 `tools/release/smoke.py` | PASS | 版本/SHA/Bundle digest、check/run/call/lock/Tool/Worker/Foreign/Provider、strict fail-closed |
| 归档-only 冷安装（Ubuntu 24.04 glibc 2.39、`--network none`、非 root、无 Cargo） | PASS | `tools/release/cold-install.sh` exit 0 |
| 冻结外部 conformance（7 类） | PASS | `callable_registry`/`plugin_worker`/`foreign_kernel`/`resource_provider_cli`/`package_pinned_git`/`tool_analysis_consumer`/`negative_security` 全部 PASS |
| Bundle 缺失 fail-closed | PASS | smoke：移走随附 `stdlib/` 后 `打印` 以 `kernel.unavailable` 拒绝 |
| strict L1 | **UNSUPPORTED（本 RC）** | 同归档 smoke 在无 namespace/bubblewrap 环境 fail-closed；未声明隔离 PASS |
| G4 性能（共享节点） | **WARN**：9/9 工作量 `MEASURED` 且 correctness `VERIFIED`；p50 相对 rc.5 变化 −1.85%～+6.16%（全部低于 15% 阈值）；`factorial-run` 峰值 RSS +27.28% 超过 20% 审查阈值，已在 G4 报告中标记 investigate | `perf.json`（共享 powersave 节点、真实负载）；**不是**专用节点 PASS |

## 4. 发布物与官方来源

- 归档与校验文件由 CLI 仓 Gitea Release `v3.0.0-rc.7` 提供；`release-evidence.json`
  由 `tools/release/release_index.py` 从**实际归档字节**、Bundle receipt 和
  pipeline #176 生成，并由根 `scripts/reconcile-releases.py --plan` 独立复核
  tag→SHA、资产大小、资产 SHA256、索引摘要与同 SHA CI。
- 根仓接受记录（本文件）与公开发行数据投影由根仓生成；只有本记录接受的
  平台/版本可以进入官网推荐。

## 5. 公开发行数据投影

投影消费者契约不变：`/data/current.json` 指针 + `/data/snapshots/<sha256>.json`
不可变快照，由 `scripts/project-release.py` 从
`reconcile-releases.py --plan` 事实、本接受记录和固定根提交的递归组件目录生成。
投影结果与官网 TypeScript 校验器同形（组件/发行/资产/offer/推荐/撤回），
不新增第二套版本表或发布服务。

根仓 Release `v3.0.0-rc.7` 携带：接受记录、`current.json`、快照
`snapshots/<sha256>.json`、`release-gates.json`、`reconcile-report.json`、
冻结 conformance 清单与 G4 报告，作为本次接受不可变的公开证据。

## 6. 延期/未验证项（不参与本次 Linux 范围必需门禁）

| 项 | 真实状态 | 范围 | 责任/追踪 | 复核条件 |
| --- | --- | --- | --- | --- |
| Windows x86_64 原生运行 | build-verified + Wine 容器级 smoke；**非 supported** | windows-x86_64 | marqdo-cli#26 | 原生 Windows runner 构建/运行/ABI 证据通过后单独接受 |
| macOS arm64/x86_64 | UNSUPPORTED（本预发布不承诺） | macos | marqdo-cli#26 | 真实 macOS 构建与运行 lane |
| Linux strict L1 隔离 | UNSUPPORTED（同 SHA fail-closed 已测） | linux-strict | marqdo-cli#13 / stable 门禁 | 一次性 VM、非 root、同 SHA PASS |
| G4 性能 | 共享节点 WARN：9/9 correctness VERIFIED，p50 全部 <15%；1 项小工作量峰值 RSS +27.28% 超审查阈值，原因未在共享节点复测（避免占用开发机资源），标记为 investigate | linux-x86_64 | marqdo-cli#26 / stable 门禁 | 专用固定节点 paired-run PASS；RSS 异常项须定位或证明为环境噪声 |
| 安装包/元数据签名 | unsigned（仅 SHA256 完整性） | distribution | marqdo#85 / stable 门禁 | 平台签名/公证与真实性验证 |
| MQDH / AI 真实模型 | 不在本次接受范围 | app/ai | marqdo#57、app-harness、ext-ai | 受保护真实模型 E2E PASS 后独立发布 |
| 官网生产 `/data/` 托管接入 | 数据已生成并公开为根 Release 资产；生产域名托管接入未在本记录验证 | website | marqdo#83/#84 | 匿名下载/摘要/安装 smoke 与撤回演练通过 |

## 7. 未验证声明

- 本记录不声称 Windows/macOS 支持、不声称 strict 隔离 PASS、不声称专用节点性能 PASS。
- 本记录不断言官网生产页面已消费本次投影；该闭环由官网工单以真实部署证据确认。
- 历史 rc.6 及其之前发布不被本次接受追溯改变；新版本或依赖变化后必须重新接受。

## 8. 回滚

若本候选被拒绝：根仓恢复 `cli` gitlink 到上一接受提交 `afea4f9`
（rc.6 之后、本候选之前的根固定组合），重新生成投影并以新的 revision 更新指针；
已发布 tag/资产保持不可变，不回写、不覆盖。若已公开数据出现安全问题，先阻断
源下载，再更新分发状态与公开指针。
