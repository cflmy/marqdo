# 公开发行政策：按产品、平台与能力范围接受

本文是 Marqdo 主仓库唯一现行的**公共预发布（Beta/RC）与公开发行数据**政策。
它落实 [marqdo#85](https://github.com/cflmy/marqdo/issues) 的范围化发行决定，
并取代此前把“全部平台、全部 active 组件、全部 Stable 门禁”同时列为公共 Beta
共同前置条件的表述。长期多平台目标、Stable/LTS 义务和真实证据标准不变。

## 1. 发行单位

一次公开发行只承诺**产品 × 平台 × 版本 × 实际能力范围**这一个四元组：

- 产品：本政策覆盖 `marqdo` 基础发行（同源 CLI、必需的 Provider Worker
  与单一官方 Stdlib Bundle）与 `mqdh` 应用发行（Marqdo Harness 工作台，
  以应用归档为主资产，按声明兼容范围管理 Marqdo 运行时）。独立 Tool/Ext 与
  知识资产按各自仓库和工单单独判断，不因本政策自动获得推荐资格。
- 组合：一份投影快照可以包含多个产品的接受记录；不同产品的版本序列互相
  独立（例如 `mqdh` beta 固定一个已接受的 `marqdo-cli` RC 运行时），同一
  发行事实在快照中只登记一次。
- 平台：只承诺该次发行真实验收过的目标（基础发行为 `x86_64-unknown-linux-gnu`，
  最低 glibc 2.39；MQDH 应用为安装器平台，见 §2.2）。未纳入本次范围的其他平台
  保留真实状态，不得标为 supported。
- 版本：各自仓库现行版本序列中的真实预发布版本；不得把 Beta/RC tag 标成 Stable，
  不得移动或重写已发布 tag，不得用同版本号发布不同字节。
- 能力范围：该版本公开承诺的能力与明确关闭/未经验证的可选能力必须同时列出。

以下事实**相互独立、互不推导**：组件 CI 通过、组件真实发布、消费者/根仓集成
验收通过、根仓接受为推荐发行、公开数据投影发布。

## 2. 渠道与版本

| 渠道 | 用途 | 版本形态 | 对外承诺 |
| --- | --- | --- | --- |
| Alpha | 研发/架构验证 | `-alpha.N` | 仅说明实验目的，不作为普通用户推荐 |
| Beta | 公共测试与反馈 | `-beta.N` | 声明范围内可安装并完成核心操作，公开已知限制 |
| RC | 面向明确正式版范围的候选 | `-rc.N` | 按拟发布 Stable 的门禁验收，不借 RC 规避门禁 |
| Stable | 稳定发行 | 无预发布后缀 | 全部公开支持范围完成正式验收与维护承诺 |

- 渠道由真实版本字符串决定，并与 GitHub Release 的 prerelease 标记一致；Gitee 镜像沿用同一 tag 与标记。
  已存在的合格 Beta/RC 按原渠道展示；需要新发行时创建新的不可变版本并重新验收。
- 版本号由责任组件仓库决定，主仓库不另建全生态版本权威，也不手工维护“最新版本表”。
- 应用（app）产品的发行 tag 为 `mqdh-v<version>`；接受记录中的应用组件可以声明一个与产品版本不同的运行时发行版本（例如 MQDH beta 固定已接受的 `marqdo-cli` RC）。
- 一份接受记录只对应精确版本、平台、依赖组合、发行资产与验收证据；依赖或版本
  变化后必须重新接受。

### 2.1 时间线（唯一现行状态）

| 时间 | 事件 | 状态 |
| --- | --- | --- |
| 2026-12-01 | 根 `v3.0.0-beta.1` 过渡公共 Beta 快照（CLI rc.6） | `superseded`，不再推荐 |
| 2026-12-02 | CLI `v3.0.0-rc.7` 接受并发布（根 `7d29fa20…`） | `accepted`，RC 渠道 |
| 2026-12-02 | MQDH `v0.1.0-beta.1` 发布并由根接受（根 `228ce405…`） | `accepted`，Beta 渠道 |
| 2026-12-02 | 根投影 `v3.0.0-beta.2`（revision 1）与官网 `/data/` 生产接入 | `superseded`，官网已前进到后续 revision |
| 2026-12-03 | 维护者批准 `marqdo-app-harness#31`：Tauri 2 为 MQDH 唯一桌面封装，三平台主产物 deb/NSIS/DMG | `accepted`（架构决定） |
| 2026-12-03 | MQDH Tauri Linux `.deb` 候选（范围化 Beta） | 以组件 Release、根接受记录与投影 revision 为准 |
| 2026-12-04 | marqdo#114：内部领域聚合重组、公共源码投影、GitHub Actions 唯一构建、GitHub/Gitee 双源发行迁移 | 进行中；本次迁移完成前旧 Gitea Release/接受记录仍是历史发行事实，新发行必须走 GitHub Actions 与公共投影 |
| 2026-12-04 | marqdo#119 / marqdo#120：版本冻结为 `3.1.0-beta.1`，根 tag `v3.1.0-beta.1`，Bootstrap 解环与首个公共 GitHub Release + Gitee 同字节镜像 | 进行中；只有 G0–G9 全部门禁真实通过并完成双源匿名读回才能转为 `accepted`，冻结期间中间候选不创建 tag/Release |
| 2026-12-04 | marqdo#126：废止“全生态/全平台一起发”的冻结门禁。CLI 为零生态依赖构建/运行/发行单元；Std 只依赖 CLI；Tool 只依赖 CLI；Ext 可显式选装 Std；App 按需组合且无环。按组件×平台独立发行，Beta 只要求当前资产自身门禁 | `accepted`（维护者架构决定）；#119/#120 中与本文冲突的门禁作废 |

历史状态只通过 Gitea Release/评论追溯；不得据此再维护第二份“当前版本表”。

### 2.2 MQDH 应用安装器范围

MQDH 是一个产品 × 平台 × 版本 × 能力范围的应用发行，桌面封装以 `marqdo-app-harness#31`
为唯一标准：

| 平台 | 主产物 | 最低范围 | 当前状态 |
| --- | --- | --- | --- |
| Linux x86_64 | `.deb`（Tauri，内置 Node） | glibc ≥ 2.39 / Ubuntu 24.04、Debian 12 | 可构建；接受取决于同 SHA 证据与真实安装记录 |
| Windows x86_64 | NSIS `.exe` | Windows 10 22H2 / 11 x64 | GitHub Actions `windows-2022` 原生构建；接受取决于同 SHA 证据与真实安装记录 |
| macOS Apple Silicon | `.dmg` | macOS 11+ | GitHub Actions Apple Silicon 原生构建；无 Developer ID 时如实 unsigned，接受取决于同 SHA 证据与真实安装记录 |

- 一次完整三平台发行要求三个平台的真实原生构建与安装证据；缺少 agent 时只允许
  维护者明确批准的范围化发行，必须在 Release body、接受记录与投影中标注缺失平台。
- 不接受 Wine、交叉编译或模拟窗口作为 Windows/macOS 的 `supported` 证据；只可记为
  `build-verified` 或 `UNVERIFIED`。
- 安装器与 portable 归档共用同一 `mqdh-release.json` / `release-evidence.json`
  合同；安装器以追加 `installers` 字段登记，不建立第二套版本表。
- MQDH 应用发行由公共 `marqdo-app` 仓的 GitHub Actions 工作流执行（三平台原生矩阵）：
  内部源 SHA → 公共投影 SHA → Actions 实际 checkout → 最终安装器字节链路必须可核验。
  证据包含 workflow、run_id/run_attempt/run_url、实际 checkout SHA、平台、资产
  size/sha256；发布由 `release.yml` 在受保护环境创建 GitHub Release，Gitee 由
  `mirror.yml` 镜像同一 tag 与原始字节。无真实 run/匿名回读时保持 `blocked`。
- Windows 安装器签名、SmartScreen 状态与 macOS 公证状态必须真实记录；无凭据时如实
  `unsigned`，不得伪造可信标识。

## 3. 平台支持状态

| 状态 | 含义 | 是否可进入推荐发行 |
| --- | --- | --- |
| `supported` | 在真实目标环境完成本政策 B1 门禁 | 是 |
| `build-verified` | 只验证了构建/交叉编译，未在目标环境真实运行 | 否 |
| `experimental` | 维护者批准的受限实验分发（需单独政策） | 默认否 |
| `unsupported` | 本次范围明确不支持 | 否 |
| `not-applicable` | 该资产没有平台维度（如 `.sha256`、证据 JSON） | 不单独推荐 |

仅在其他平台完成测试不能替代当前平台的真实运行。容器可用于 Linux 指定 ABI/
发行版证据；容器级 Windows 兼容运行（如 Wine）只能记为 `build-verified` 级
补充证据，不得声明为原生 Windows 支持。

## 4. 门禁分级

### 4.0 依赖矩阵与独立发行（marqdo#126，优先于本节后续历史条款）

- 允许的硬依赖：Std → CLI；Tool → CLI；Ext → CLI、可选显式 Std；App → CLI/Std/Tool/Ext，但依赖图必须无环。CLI 不依赖任何 Marqdo 生态组件（不读 Bundle pin、不取 Bundle、不等待根批准）。
- 发行单元是“组件 ID × 组件版本 × 目标平台/架构 × 制品角色”。一个平台构建并完成该资产的必要检查即可发布；其他平台未完成/失败不阻塞，也不得把未运行说成通过。
- Beta 只要求当前资产满足 B0 底线与 B1 的相应项；全部组件、全部平台、双源镜像、官网生产部署与真实用户反馈都不是 Beta 的前置条件。
- 跨组件组合测试记录为组合验收（`checks_with`），不得转成构建 `needs` 或“先有对方 Release”的等待条件。

### B0：公共发行底线（不得延期）

| 编号 | 要求 | 最低证据 |
| --- | --- | --- |
| B0-01 | 发布来源可信，tag 与实际源提交一致 | GitHub tag→公开提交 SHA、GitHub Actions run/job、实际 checkout 与 `SOURCE_MAP.json` 映射；Gitee 同 tag/commit |
| B0-02 | 资产完整，发布字节与验收字节一致 | 资产名/大小/SHA256，下载回读 |
| B0-03 | 无已知未控制的严重安全风险 | 安全相关检查与已知问题审查 |
| B0-04 | 无已知严重数据损坏/不可恢复升级风险 | 真实使用路径测试；升级时给出恢复方案 |
| B0-05 | 不绕过既有权限与隔离机制 | 权限负例、未授权拒绝、strict fail-closed |
| B0-06 | 密钥、凭证、用户文稿与模型数据受保护 | 凭据扫描、日志与资产检查 |
| B0-07 | 真实状态公开，不伪造 PASS/稳定性 | 发行说明、证据与公开数据一致 |
| B0-08 | 有可用的反馈、诊断与安全报告路径 | Issue 入口、`inspect --environment` 导出 |
| B0-09 | 未验证的自动安装/自动更新保持关闭 | 真实检查；人工下载路径可用 |
| B0-10 | 撤回或摘要不符的资产不再提供/推荐 | 分发状态与公开数据撤回记录 |

### B1：当前范围必需门禁

对每个实际公开支持的产品/平台，必须在本机或真实受信环境实际执行并留证：

1. 固定源提交与依赖锁，独立构建通过；
2. 实际目标平台安装、启动、版本读取与代表性核心操作通过；
3. 核心单元/集成/必要负例测试真实通过；
4. 发布产物可从官方来源下载，且与验收使用的字节摘要一致；
5. 安装说明与依赖方式真实可用；
6. 声明的能力在该平台可用，未验收能力明确关闭；
7. 进入根仓推荐时，对精确锁定组合完成该产品/平台的集成验收；
8. 权限、失败诊断与数据保护与该平台匹配。

### B2：明确延期项

不属于本次公开承诺，可在有真实原因、影响范围、隔离说明、责任工单和复核条件时
延期；延期只改变本次发行决定，不改变测试结果的真实状态。

### S：Stable 补充门禁

全部正式支持平台的构建/运行验收、strict 一次性 VM PASS、专用固定性能节点、
系统安装包签名/公证、代表性真实外部环境、真实用户反馈与维护承诺。公共 Beta/RC
可以保留这些为后续义务，但不得伪造为已完成。

## 5. 发行阻塞的判定

- Issue 关闭数量不是发布门禁；每项阻塞必须写明影响的产品/平台/能力范围、
  是否在当前必需依赖闭包内、真实证据、责任仓库与复核条件。
- 适用门禁必须 `PASS`；`UNVERIFIED`、`BLOCKED`、`FAIL` 不满足必需 PASS。
  与当前范围无关的延期项不参与该范围的 AND 判定，但必须保留真实状态。
- 影响共享安全、ABI 或权限的失败不能按平台简单拆分，必须先分析影响再决定范围。

## 6. 接受记录

根仓接受一个推荐发行时，在 `docs/release-acceptance/` 增加一份记录
（示例与字段校验见 `scripts/project-release.py`）：

```text
docs/release-acceptance/<product>-<platform>-<version>.json
```

必备内容：

- `product`、`channel`、`version`、`platform`（target/OS/arch/最低运行时）；
- 精确的已发布组件清单：仓库、tag、源 SHA、`release-evidence.json` 摘要、
  已验证资产（名称/大小/SHA256/目标）；
- 该发行随附 Bundle 的组件身份（id + 源 SHA），必须与根 gitlink 一致；
  应用产品可以按 `version` 额外固定一个与产品版本不同的运行时发行；
- 本次启用与明确排除的能力、实测门禁结果与证据链接；
- 延期项（状态、范围、责任工单、原因、风险、复核条件）；
- 根投影使用的基线提交、公开接受记录 URL、根发行 URL、安装指南 URL；
- `decision`（`accepted`/`rejected`）、`reviewer`、`accepted_at`。

接受记录必须满足：被接受组件的发布源 SHA = 该组件在根 Git tree 中的 gitlink；
Bundle 记录的每个组件源 SHA = 根 gitlink；资产与 `release-evidence.json` 由
`scripts/reconcile-releases.py --plan` 独立核验通过。任一条件不满足即拒绝推荐。

## 7. 公开发行数据投影

根仓是公开推荐数据的唯一生产者。`scripts/project-release.py` 接受一个或多个
接受记录（`--acceptance` 可重复），把各产品的 offer 合并进同一不可变快照与
当前指针，避免官网为不同产品读取不同数据源。它从以下真实输入派生：

1. GitHub Release/镜像与 `SOURCE_MAP.json` 的已核验发布事实（`scripts/public/reconcile-public.py` 报告）；
2. `docs/release-acceptance/` 中通过上述校验的接受记录；
3. 固定根提交的递归组件目录（`components.toml` + gitlink + `.gitmodules`）。

输出遵循官网既有契约：

```text
/data/current.json                 # 指针：revision、snapshot、sha256、verified_at
/data/snapshots/<sha256>.json      # 不可变快照：组件、发行、资产、offer、推荐、撤回
```

根 Release 携带上述两份文件；官网发布构建从根 Release 读取、校验根提交身份与快照摘要，
并把同一份文件随站点部署到生产 `/data/`。仓库文档不另存一份“当前发行数据”。

规则：

- 只有 `integration_state = accepted` 的发行可以进入推荐；未被根仓接受的独立发行
  可出现在独立发行区，但不得自动进入推荐组合。
- 未验收平台不提供普通用户下载；不把其他平台资产伪装成当前平台下载。
- 新平台/新版本不覆盖已有合格平台的下载入口；撤回的发行/资产不得恢复推荐。
- 数据快照不可变、指针单调递增；通知丢失或重复由现有 Reconcile/定时补偿处理。
- 禁止建立第二套组件登记、版本表或发布服务；官网只读消费该投影。

## 8. CI 与权限边界

- 内部源码、Issue 与合并权威仍在自建 Gitea；**公共源码、官方 Release 与 CI/CD 只有一套实现**：GitHub Actions 是唯一构建/测试/打包/发布平台，GitHub 是原始 Release 渠道，Gitee 是同一字节的国内镜像。Woodpecker、Gitea Actions、Gitee Go 与任何第二远程构建均退出生产与候选验收。公共 runner 不持有 Gitea 凭证。
- Reconcile 只读核验并协调追踪 Issue，不合并、不推送、不扩大权限。
- 发布权限、签名密钥与真实模型 Secret 只在受保护的 GitHub environment/维护者处；本政策不授予
  任何自动化发版权限。tag/Release 需要维护者在冻结 SHA 上明确批准；PR/fork 工作流
  不接触 secrets，不执行外部 PR 代码。
- 修复与发布失败保留真实日志，用新候选重试；已发布 tag/资产不可变。

## 9. 当前范围

| 项 | 真实状态 |
| --- | --- |
| `marqdo` 基础发行 / Linux x86_64 (glibc ≥2.39) | 纳入首个公共预发布（`v3.0.0-rc.7`，RC 渠道），见 `docs/release-acceptance/` |
| Windows x86_64 | `build-verified` + Wine 容器级运行 smoke；不提供公开下载，不是 supported |
| macOS arm64 / x86_64 | `unsupported`（本预发布不承诺） |
| Linux strict L1 | 本 RC 记为 `UNSUPPORTED`（同 SHA fail-closed 证据）；Stable/LTS 需一次性 VM PASS |
| G4 性能 | 共享节点 `WARN`（维护者 RC 例外）；Stable/LTS 需专用固定节点 |
| View / Lint / Knowledge / Prove 正式发行 | 独立跟踪，不阻塞 `marqdo` 基础发行 |
| `mqdh` 应用发行 / Linux x86_64 (glibc ≥2.39) | 纳入公共 Beta（`0.1.0-beta.1`，Beta 渠道，便携工作台归档 + 用户级安装；原生桌面壳与自动安装为延期项），管理运行时固定 `marqdo-cli v3.0.0-rc.7` |
| MQDH / AI 真实模型 | MQDH 发布范围不包含真实模型对话的门禁声明；该能力独立跟踪 |
| 官网生产数据接入 | 已完成：根 Release `v3.0.0-beta.2` 的 revision 1 投影由官网发布构建承载，`/data/` 与站点同次部署；marqdo#114 迁移后官网改读 GitHub 原始 Release 与 Gitee 镜像状态（迁移验证前保持现有数据） |

## 10. 变更与回滚

- 本政策的修改走主仓库 PR；与既有 `docs/DEVELOPMENT.md`、组件发布文档冲突时以
  本文为准，并同步修订冲突段落，不并行维护两套现行门禁。
- 回滚使用新的根集成提交恢复上一组通过的 gitlink；不改写已发布 tag/资产。
- 已接受范围出现安全/数据问题或证据失效时，先阻断源下载，再更新分发状态与
  公开指针，并保留真实处理记录。
