# 公开发行政策：按产品、平台与能力范围接受

本文件定义组件独立发行、根推荐和公开数据的范围与证据。范围化发行来自 [#85](https://github.com/cflmy/marqdo/issues)，逐组件、逐平台独立发行来自 [#126](https://github.com/cflmy/marqdo/issues)。

## 1. 发行单位

公开资产按 **组件 ID × 组件版本 × 目标平台/架构 × 制品角色** 独立发布。Beta 的某个平台资产满足适用 B0/B1 后即可发布，其它平台失败或未运行时明确标出。组件依赖边界见 [架构依赖矩阵](ARCHITECTURE.md#生态构建依赖矩阵marqdo126)。协同验收、镜像、根接受和官网上线各自留证。

### 1.1 独立组件发行与生态接受的边界

组件独立发行（尤其是 CLI）只依赖该组件自身的发行门禁：受治理的组件 CI、同 SHA 原生构建与归档安装 smoke、资产身份/校验和、以及当前发行记录文档事实。外部 conformance、View/Knowledge/Prove/Lint 等下游消费者的验收/迁移/批准、根组合接受与推荐，都是**消费方/生态侧**的独立事实，**不得作为组件发行的前置条件**；否则会形成“下游等待 CLI、CLI 又等待下游”的循环依赖。

- CLI 独立发行门禁以 `marqdo-cli/docs/releasing.md` §1「Standalone component release」与「Not CLI release gates」为准。
- 下游迁移与根接受只影响生态组合、推荐与兼容性声明，不改变已发布组件的字节、版本或发行合法性；它们继续由各自责任工单跟踪，不进入 CLI 发行判定。
- 组件发布后，下游按固定已发布候选完成迁移并通过自己的组件/领域/根组合验收；不得要求 CLI 等待全生态。

根推荐按 **产品 × 平台 × 版本 × 实际能力范围** 接受。基础产品组合固定独立 CLI、同源 Worker 和已验证的 Std Bundle；MQDH 固定应用与声明的运行时组合。组件版本、产品版本和 Bundle 版本分别取自各自的发行。一次接受只覆盖实际测试的平台、依赖和能力。

### 1.2 测试阶段的发行原则

当前 Marqdo 整体处于 Beta/测试阶段。测试阶段的首要目标是让真实用户和下游组件尽快拿到可用版本、暴露问题并形成反馈，而不是在每次组件发行前完成全部生态接受、官网推荐和所有平台的完整矩阵。

因此：

- **组件独立发行不应被生态侧事实阻塞。** 根接受/推荐、官网索引、下游迁移与消费者验收、可选的性能/语义质量基准，都是发行之后的独立事实；不得反过来要求组件等待它们。
- **平台或 runner 的基础设施问题不应阻塞其他平台。** 满足 B0 与安全/数据/权限必需门禁的可用平台可以先发布；缺失平台或 runner 取消保留 `UNVERIFIED`/`BLOCKED`，在相同版本上补发，不因基础设施失败升级版本号。
- **测试阶段允许滚动补全。** 新版本先进入独立发行区并标记 `pending`，根推荐与官网快照异步跟随；禁止为了等待全量矩阵而让所有组件发行长期停在候选状态。
- **以上不降低安全底线。** 密钥/隐私、权限与隔离、数据损坏/不可恢复升级、伪造 PASS 等 B0/安全必需门禁不得延期；未运行或未通过的项目必须如实标记，不能以“测试阶段”为由写成 PASS。
- **每个发行仍有真实证据。** 至少记录组件 CI、精确源码 SHA、平台资产与摘要、冷安装/冒烟结果；缺失渠道单独重试并保留记录。

这条原则与 §1.1 一致：组件发行、根接受、镜像、官网和下游消费各自留证，互不反向阻塞。测试阶段的发行节奏以真实可用的组件版本为先，根组合推荐随后补齐。

## 2. 渠道与版本

| 渠道 | 用途 | 版本形态 | 对外承诺 |
| --- | --- | --- | --- |
| Alpha | 研发/架构验证 | `-alpha.N` | 仅说明实验目的，不作为普通用户推荐 |
| Beta | 公共测试与反馈 | `-beta.N` | 声明范围内可安装并完成核心操作，公开已知限制 |
| RC | 面向明确正式版范围的候选 | `-rc.N` | 执行明确范围的候选验收，记录转 Stable 前仍需满足的补充门禁 |
| Stable | 稳定发行 | 无预发布后缀 | 全部公开支持范围完成正式验收与维护承诺 |

- 渠道由真实版本字符串决定，并与 GitHub Release 的 prerelease 标记一致；Gitee 镜像沿用同一 tag 与标记。
  已存在的合格 Beta/RC 按原渠道展示；需要新发行时创建新的不可变版本并重新验收。
- 版本号由责任组件仓库决定，主仓库不另建全生态版本权威，也不手工维护“最新版本表”。
- 应用（app）产品的发行 tag 为 `mqdh-v<version>`；接受记录中的应用组件可以声明一个与产品版本不同的运行时发行版本（例如 MQDH beta 固定已接受的 `marqdo-cli` RC）。
- 一份接受记录只对应精确版本、平台、依赖组合、发行资产与验收证据；依赖或版本
  变化后必须重新接受。

### 2.1 Tag 与渐进发布

CLI 使用 `v<semver>`；官方 Bundle 使用 `stdlib-v<semver>`；MQDH 使用 `mqdh-v<semver>`；其它叶组件按各自工作流的 `<component>-v<semver>` 规则。确切身份由 GitHub tag 和证据决定。

可以在既有 tag 上补发尚未发布的平台或制品角色。补发证据必须绑定同一冻结源码和实际通过的目标平台 job。需要改变源码或替换已有字节时使用新版本；已有 tag、平台附件和摘要保持不可变。

### 2.2 MQDH 应用安装器合同

MQDH 是一个产品 × 平台 × 版本 × 能力范围的应用发行，桌面封装以 `marqdo-app-harness#31`
为唯一标准：

| 平台 | 主产物 | 最低范围 | 验证环境 |
| --- | --- | --- | --- |
| Linux x86_64 | `.deb`（Tauri，内置 Node） | glibc ≥ 2.39 / Ubuntu 24.04、Debian 12 | Linux 目标环境真实安装与运行 |
| Windows x86_64 | NSIS `.exe` | Windows 10 22H2 / 11 x64 | GitHub Actions `windows-2022` 原生 CI + 真实安装 |
| macOS Apple Silicon | `.dmg` | macOS 11+ | GitHub Actions Apple Silicon 原生 CI + 真实安装 |

- 每个平台独立签发安装验收证据。Release 说明和接受记录标明当前验证范围、失败和延期。
- 不接受 Wine、交叉编译或模拟窗口作为 Windows/macOS 的 `supported` 证据；只可记为
  `build-verified` 或 `UNVERIFIED`。
- 安装器与 portable 归档共用同一 `mqdh-release.json` / `release-evidence.json`
  合同；安装器以追加 `installers` 字段登记，不建立第二套版本表。
- MQDH 应用发行由公共 `marqdo-app` 仓的 GitHub Actions 工作流执行（三平台原生矩阵）：
  内部源 SHA → 公共投影 SHA → Actions 实际 checkout → 最终安装器字节链路必须可核验。
  证据包含 workflow、run_id/run_attempt/run_url、实际 checkout SHA、平台、资产
  size/sha256；发布由 `release.yml` 在受保护环境创建 GitHub Release，Gitee 由
  `mirror.yml` 镜像同一 tag 与原始字节。GitHub 官方资产无真实 run 或匿名回读证据时保持 `blocked`。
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

公共 Beta 按当前资产适用的 B0/B1 判定。其他平台、其它组件、国内镜像、官网发布与真实用户反馈各自跟踪。Stable 额外履行 §4 的 S 门禁。

### B0：公共发行底线（不得延期）

| 编号 | 要求 | 最低证据 |
| --- | --- | --- |
| B0-01 | 发布来源可信，tag 与实际源提交一致 | GitHub tag→公开提交 SHA、GitHub Actions run/job、实际 checkout 与 `SOURCE_MAP.json` 映射 |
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
- 平台无关的扩展源码包可使用 `target` 为 `any`/`source` 的归档进入产品接受记录；
  它不得冒充平台二进制资产，平台覆盖仍由各目标平台上的扩展验收门禁限定；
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

1. 已核验的发布事实及资产身份，公共 Release 与镜像使用 `scripts/public/reconcile-public.py` 核对；已部署的历史快照保留其原始输入和证据。
2. `docs/release-acceptance/` 中通过上述校验的接受记录。
3. 固定根提交的递归组件目录（`components.toml` + gitlink + `.gitmodules`）。

输出遵循官网既有契约：

```text
/data/current.json                 # 指针：revision、snapshot、sha256、verified_at
/data/snapshots/<sha256>.json      # 不可变快照：组件、发行、资产、offer、推荐、撤回
```

官网采用 **B 方案（外挂 `/data/*` 实时代理）**：只读消费根生成的指针与快照，EdgeOne Edge Function（`edge-functions/data/[[path]].js`）同源代理 S3 `public-data/latest/` 并校验指针与快照 SHA-256；站点 HTML 保留构建期静态兜底，下载页与发行历史页在浏览器侧按 `revision` 增量拉取并校验 SHA-256 后刷新。现网状态以实际 [下载入口](https://marqdo.com/download/) 与 [/data/current.json](https://marqdo.com/data/current.json) 为准。

公共发行工作流完成匿名回读后发送 `mirror-release`，根仓的 `site-data` 随即校验发布事实并生成快照，先发布摘要寻址数据，再更新并回读 S3 `public-data/latest/current.json`。**数据发布不触发 EdgeOne 重建或部署**。**严禁**为官网配置 Woodpecker `cron` 或任何定时空转轮询部署，也不得因纯发行数据更新重复触发 EdgeOne 构建与部署；EdgeOne 仅允许在官网源码变更或维护者显式触发 `deploy_site=true` / Woodpecker `manual` 时部署。确认上线须在正式域名回读构建身份（`data_mode: "edge-proxy"`）、实时指针、快照 SHA-256 与关键页面。

规则：

- 只有 `integration_state = accepted` 的发行可以进入推荐；未被根仓接受的独立发行
  可出现在独立发行区，但不得自动进入推荐组合。
- 未验收平台不提供普通用户下载；不把其他平台资产伪装成当前平台下载。
- 新平台/新版本不覆盖已有合格平台的下载入口；撤回的发行/资产不得恢复推荐。
- 数据快照不可变、指针单调递增；通知丢失或重复由现有 Reconcile/定时补偿处理。
- 禁止建立第二套组件登记、版本表或发布服务；官网只读消费该投影。

## 8. CI 与权限边界

- 内部源码、Issue 与合并权威仍在自建 Gitea；**公共源码、官方 Release 与 CI/CD 只有一套实现**：GitHub Actions 是唯一构建/测试/打包/发布平台，GitHub 是原始 Release 渠道，Gitee 是同一字节的国内镜像。官网部署和 DSH 插件的 npm 分发按[仓库规范](REPOSITORY-CONVENTIONS.md#6-独立-cicd-与证据)独立交付。公共 runner 不持有 Gitea 凭证。
- Reconcile 只读核验并协调追踪 Issue，不合并、不推送、不扩大权限。
- 发布权限、签名密钥与真实模型 Secret 只在受保护的 GitHub environment/维护者处；本政策不授予
  任何自动化发版权限。tag/Release 需要维护者在冻结 SHA 上明确批准；PR/fork 工作流
  不接触 secrets，不执行外部 PR 代码。
- 修复与发布失败保留真实日志，用新候选重试；已发布 tag/资产不可变。

## 9. 发行与镜像的事实来源

- 发布资产与 SHA-256 查 [GitHub 原始 Release](https://github.com/cflmy/marqdo/releases)、各组件发行和相应 Actions run。根接受查 `docs/release-acceptance/`；官网推荐查线上指针与快照。
- Gitee 是同 tag、同原字节的国内镜像。配额限制时，已批准的对象存储或分卷可作为分发路径，必须记录公开清单、重组方式、原始体积与 SHA-256 核验证据。镜像缺失、部分完成和完整可用分别记录；镜像异常不使 GitHub 原始发行失效。
- 早期 Gitea Release、Woodpecker 日志和范围化接受记录只用于复现当次历史交付。[^migration]

[^migration]: [只读对账运行](https://github.com/cflmy/marqdo/actions/runs/47362254002) 与 [独立发行记录](https://github.com/cflmy/marqdo/releases/tag/v3.1.0-beta.1)。

## 10. 变更与回滚

- 本政策由主仓库维护。与既有 `docs/DEVELOPMENT.md`、组件发布文档冲突时以
  本文为准，并同步修订冲突段落，不并行维护两套现行门禁。
- 回滚使用新的根集成提交恢复上一组通过的 gitlink；不改写已发布 tag/资产。
- 已接受范围出现安全/数据问题或证据失效时，先阻断源下载，再更新分发状态与
  公开指针，并保留真实处理记录。
