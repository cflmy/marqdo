# 仓库开发规范（生态级）

本文件把 [marqdo#10](https://github.com/cflmy/marqdo/issues) 与 [marqdo#114](https://github.com/cflmy/marqdo/issues) 及既有架构/开发/迁移文档中的仓库组织要求整理为**可执行的仓库规范**，供主仓库、领域聚合仓和功能仓共同遵守。它不新建第二套权威：仓库身份仍以 `components.toml` + Git tree/gitlink + `.gitmodules` 为准，合同仍以各仓现行规范为准，流程细节以 [DEVELOPMENT.md](DEVELOPMENT.md)、[ARCHITECTURE.md](ARCHITECTURE.md)、[REPOSITORY-TASKS.md](REPOSITORY-TASKS.md)、内部迁移台账 `docs/MIGRATION.md` 为准。

## 1. 目的：防膨胀，而不是少文件

建立子仓库的唯一理由是形成**明确职责、独立开发闭环和可追溯协作**；不是为了减少单仓文件数量。任何新增仓库、目录层级、合同、清单、构建入口或发布线都必须证明：

1. 存在唯一责任所有者，且没有现成仓库能承担；
2. 有独立构建/测试/交付或独立合同边界，而不是"按功能/按文件"拆分；
3. 至少一个真实消费者或明确的默认发行需求（新增标准库还须满足 ARCHITECTURE 的准入门槛）；
4. 有可验证的激活路径（entry、测试、证据、CI），不产生空壳仓库；
5. 不引入第二套 parser、manifest、catalog、lock、版本表、制品服务或发布流程。

**治理树最多两级 gitlink**：根 → 领域聚合 → 功能组件。禁止第三级；禁止用目录复制模拟仓库；禁止为单个功能、页面、算法、表格或实验创建仓库。根只登记 `cli` 与四个领域聚合（`std`/`ext`/`tool`/`app`）；应用叶位于 app 领域内，`kind = "app"`。

## 2. 仓库准入与状态

- 新仓库必须先在根仓库开 Issue/ADR，记录责任、消费者、退出条件，并在 `components.toml` 登记 `planned`；不得先建空仓再补理由。
- `planned` 仓库允许挂载真实开发提交，但**不计完成率**、不登记 `entry`、不要求发布制品；只能有 README/必要源码/最小测试，不得批量复制模板、CI 徽章、占位实现或假入口。
- 从 `planned` 激活必须同时具备：真实实现、README（职责/构建/依赖/平台）、`AGENTS.md`（本仓边界与路由）、可执行 CI 入口、真实正反例、交付/发布方式、候选证据；并在父级 catalog 登记 `entry`。
- 只有规范/fixture 的仓库允许源码归档交付，不强制二进制；但必须有确定性归档与证据。
- 应用（`kind = "app"`）只允许在 app 领域内登记，ID 为 `app-<name>`、路径为 `<name>`、`release = "optional"`。应用依赖 active 叶组件，不能被其它组件依赖，也不进入基础发行；激活时必须登记真实 `entry` 与独立 CI。
- `active` 仓库不得回退为"文档占位"；若失去责任，必须记录替代仓库与迁移/归档计划。

## 3. 角色与禁止事项

| 所有者 | 应做 | 禁止 |
| --- | --- | --- |
| 功能仓库（core/stdlib/extension/tool/test） | 自身实现、测试、制品、发布、消费上游候选、修复本仓缺陷 | 实现其它仓库功能；依赖父仓或兄弟仓 checkout；复制其它仓实现/parser/合同；偷偷替换上游逻辑 |
| 应用仓库（app） | 下游产品装配、生态安装/更新、文稿执行与知识复用；独立 CI/发行 | 发布公共语言/运行时合同；复制生态生产源码；被基础组件依赖 |
| 领域聚合仓（`kind=domain`） | 领域合同、组合、领域候选 gitlink、领域验收、通知父仓 | 重复叶子实现；第二套调用协议；登记后代到根 catalog |
| 根仓库 | 展开依赖、传播协调、全局候选、递归集成、正式发行、滞后报告 | 实现子组件业务；批量直接改子仓代码；成为每个仓的构建前置 |
| CLI | 语言/通用能力、公开协议、CLI/Worker/基础产品打包 | 生态调度代码；反向依赖 stdlib 源码；物理拆仓 |
| Conformance | 独立公共契约运行验收 | 取代组件自测；伪造未支持平台的 PASS |

## 4. 每个 active 仓库的最低文件集

```text
<repo>/
├── README.md                 # 职责、构建、测试、依赖、支持平台、状态
├── AGENTS.md                 # 本仓边界、禁止项、输入/输出、工单路由（含规范标记）
├── scripts/ci.sh             # 非交互构建+检查+真实功能测试；失败非零；不打印秘密
├── scripts/package.sh        # 有制品时：生成候选并验证冷使用
├── scripts/upstream.sh       # 有外部依赖时：消费候选/生成最小依赖更新
├── tests/ 或 fixtures/       # 真实正反例
└── docs/ 或 spec/            # 公开接口/合同/证据
```

允许复用现有脚本名（如 `scripts/test.sh`、`scripts/acceptance.sh`、`scripts/package-tool.sh`），远程 CI 由根治理的 GitHub Actions 计划执行本仓入口，与发布权限分离。 `entry` 必须真实存在、可本地执行、非交互、默认无网络写副作用。构建产物、缓存、日志只写声明输出（如 `MARQDO_CI_OUT`），不得污染源码树；不得提交 `target/`、`dist/`、浏览器产物、凭证或本地绝对路径。

## 5. `AGENTS.md` 规范

每个 active 仓库必须有 `AGENTS.md`，以 `<!-- marqdo:repo-conventions v1 -->` 开头，并至少包含：

1. 本仓定位、catalog ID、父级、唯一权威合同/输入；
2. 必做/禁止边界（不复制、不越界、不建第二目录/清单/合同/发布线）；
3. 构建/测试入口、实际依赖输入、证据要求（SHA、摘要、平台、命令、退出码、日志；未运行 = UNVERIFIED）；
4. 工单路由（上游合同缺陷去哪、跨仓组合如何晋升）；
5. 指向 [智能体开发流程](DEVELOPMENT.md#智能体领取与交付工单) 中的通用执行规则；根规范链接：`https://github.com/cflmy/marqdo/blob/main/docs/REPOSITORY-CONVENTIONS.md`。

内部仓模板为 `docs/templates/AGENTS.component.md`。`AGENTS.md` 只写本仓边界，不复制全局规范正文；合同正文仍只在唯一权威仓维护。

## 5.1 公共协议与能力契约准入

每个 active 仓的公开能力（CLI 参数与输出、Analysis/Observation/诊断对象、Tool manifest、Provider/插件/Worker 错误边界、应用消费的公开合同）必须有唯一所有者、现行合同、真实正反例和可复现验收。新增或修改公共能力时：

- 先按 CLI `spec/protocol-evolution.md` 与 ADR-0077 判定内部实现/兼容扩展/能力合同替换/核心破坏；公共协议不使用版本号，普通能力增长只新增能力身份，不改变协议身份，不要求无关组件改 manifest、重编译或重新发行。
- 扩展有稳定 ID、挂载点、`{critical,data}` wrapper、预算、缺失语义与正负例；未知非关键可忽略，未知关键拒绝；不得把扩展用作第二字段字典、权限来源或动态代码入口。
- 能力声明必须来自真实构建/安装事实（形如 `{features}`）；消费者只声明实际需要的能力，禁止产品版本猜测、历史协议探测、旧解码 fallback 或自动降级。同一能力只有一个所有者与一份数据合同，已有 ID 优先复用。
- 验收必须包含当前合同基线消费者→新生产者、新消费者→基线生产者、缺少必需能力、未知关键、重复键、预算/资源、版本成员拒绝与安全负例；未运行明确 `UNVERIFIED`。父级/领域不因能力扩张强制无关组件同步发版。
- 核心语义变化按架构 ADR 流程；不得以增加版本号/数字、重命名或把必需语义标记为可选来绕过。规则正文以责任仓现行 spec/ADR 为准，本文件只做准入要求，不建立第二套协议规范。

## 5.2 错误与恢复路径准入

每个 active 仓的公开能力必须同时定义失败路径与安全恢复路径：稳定错误码/失败状态、真实位置与因果、责任层可证实的下一步；无法确定时明确未知。文本与机器输出必须一致，建议命令/参数/签名必须来自真实当前事实且可验证，源码修改必须绑定 digest 与范围，建议不得自动执行、授权或重试未知副作用。CLI 基础诊断零生态依赖；共享语义复用 CLI `spec/diagnostics.md` 与既有公开边界，禁止各仓复制 parser、错误协议或维护反逻辑。新增/修改公共错误须有真实负例、指导有效性测试与成功回归；仅有通用错误码或字符串提示不满足准入。未运行项写 `UNVERIFIED`，不得以诊断字段存在冒充质量通过。

## 6. 独立 CI/CD 与证据

- 每个 active 功能仓必须能在**全新临时目录独立 clone**、无父仓、无兄弟源码、无隐式 PATH/缓存的情况下完成声明的构建与测试；可从公开权威来源下载固定 SHA/摘要的依赖，冷安装阶段禁网。
- 依赖 CLI 的组件用绝对 `MARQDO_BIN` 并验证相应 `SOURCE_SHA`/制品；需要外部 Bundle 时用显式 `MARQDO_STDLIB_DIR`，不得用它替代最终发行默认 Bundle 检查。
- 工具链、镜像、锁文件、target、CI 脚本变化必须进入缓存 key；cache hit 不是 PASS；测试脚本与持有发布密钥的脚本分离。
- 普通 push/PR 只做检查与回归；发布仅消费**准确同 SHA** 的受保护 tag/批准工作流；不得用历史 PASS、浮动分支或 tag 名代替。CI 权威只有 GitHub Actions（Woodpecker 已退出），公共 workflow 由根治理、经投影生成，功能仓不得用 nested `.github` 工作流接管顶层发布。
- 正式发布必须记录：tag→完整 source SHA、真实 CI 证据、资产 basename/size/sha256、实际依赖身份、平台。发布后通知失败只重试通知，不重复发布或覆盖已公开资产。
- 应用（`kind = "app"`）发行使用应用自身的 `mqdh-release.json` + `release-evidence.json`（`app.source_sha`、平台、归档 size/sha256、已测试运行时依赖 SHA）。根 `reconcile-releases.py` 对 app 发行走同一核验路径（tag→SHA、同 SHA GitHub Actions run/job、资产匿名逐字节回读、依赖与根 gitlink 一致），不得另建第二套发行协议；应用可以固定一个与产品版本不同的运行时发行版本。
- 大资产（如应用归档）必须从公开 Release 匿名回读并核对 size/sha256；存储/CDN 吞吐不足时可用并发范围请求，但完整性只能由摘要判定，不得用“上传成功”代替回读。
- 每个 release 只对应一个有效的根追踪 Issue；被后续发行取代的追踪任务在 Issue 中记录 `superseded` 原因后关闭，同一消费者不得并存两套“当前”上游任务。

## 7. 四种事实与晋升

必须分别记录，禁止推导：

1. 组件提交已通过本仓 CI；
2. 组件 release 资产已完整发布；
3. 消费者已对特定候选组合验证/接入；
4. 领域或根主分支/正式发行已接受该组合。

晋升顺序：组件提交 C2（组件 PR + 组件 CI）→ 领域提交 B2（领域 PR 更新子 gitlink + 领域验收）→ 根提交 A2（根 PR 更新领域 gitlink + 递归布局/受影响组合/冷安装）。先推送子仓提交，再更新父级 gitlink；父级 PR 只改计划中的 gitlink/catalog/证据，不夹带子仓源码。禁止自动合并、自动提升或把通知成功当作下游已处理。

## 8. 单一事实源

| 信息 | 唯一来源 |
| --- | --- |
| 源码组合 | 根 Git tree 的 gitlink（递归）+ `.gitmodules` 权威远端 |
| 仓库职责/依赖/影响 | 各级 `components.toml` 的 `kind/state/entry/requires/checks_with` |
| 组件真实依赖 | 各仓 Cargo.lock/Cargo.toml、`marqdo.yaml`/`marqdo.lock`、现行 Tool/Bundle manifest |
| 发布身份与资产 | GitHub 原始 Release/tag、发布证据与 SHA-256；镜像可用性单独记录 |
| CI 结果 | GitHub Actions 真实 workflow run/job 与同 SHA 证据 |
| 推进/缺陷/搁置 | Gitea Issue/PR/评论（进度与一次性结论不进仓库文档） |
| 证据唯一性 | 同一事实只保留一处权威（Release/接受记录/CI 日志）；`docs/evidence/` 只记当次执行细节，被取代时标注 `superseded` 并链接现行权威 |

禁止手工维护"全生态最新版本表"、第二套 catalog、重复 contract、复制 lock/manifest、把组件 SHA 写进 catalog。报告、影响分析、候选计划、发布索引只做派生视图，且不成为新锁。

## 9. 硬禁止（防膨胀清单）

- 不因文件多、模块多、页面多、功能多而拆仓；不为单个功能/实验/平台建仓。
- 不建空壳仓、占位仓、镜像仓、docs-only 副本、重复服务或第二套包管理/制品服务/消息队列/Issue 数据库。公共源码只经根投影器生成，禁止为功能叶单独建 GitHub/Gitee 镜像仓或独立 CI/版本索引。
- 不复制 Markdown/语言/表格 parser 或其它仓实现；不并列维护第二份现行合同。
- 不在根/领域仓库实现子组件业务；不把子仓源码复制到父仓。
- 不让子仓依赖父仓 checkout、兄弟仓相对路径或 `../design` 类发布依赖。
- 不新增未在 catalog 的路径/仓库层级；不在根 catalog 登记领域后代。
- 不伪造 entry、CI 徽章、版本、gitlink、PASS 或发布资产；未运行写 UNVERIFIED。
- 不自动 tag/release/合并；不覆盖已公开 tag/资产；不使用未审查分支发布。
- 不提交密钥、凭证、完整 Analysis、生产配置或本地绝对路径。
- 不为 planned 仓库批量生成模板/脚本；激活时按最低集补齐。

## 10. 审核清单

**新仓/激活**：唯一职责？现有仓为何不能承担？谁消费？entry/测试/证据/发布方式齐全？planned 未计入完成率？根 catalog 与 `.gitmodules` 一致？

**子仓 PR**：只改本仓？未复制/越界？合同变更在唯一权威仓？依赖以固定身份验证？证据可复现？没有假 PASS/未验证声明？

**领域/根晋升**：只改计划 gitlink/catalog/证据？固定完整 SHA？递归布局通过？受影响消费者同候选通过？冷安装/回滚已记录？

**发布**：tag 指向冻结 SHA？同 SHA CI 真实成功？资产可下载且摘要一致？旧资产未被覆盖？通知与后续接入有追踪？

## 10.5 公共源码与发行（marqdo#114 起）

- 内部多仓，外部领域聚合：六个公共仓（`marqdo`、`marqdo-cli`、`marqdo-std`、`marqdo-ext`、`marqdo-tool`、`marqdo-app`）由根唯一投影器生成，**不为功能叶单独建镜像仓**。
- 公共 tree 必须是普通源码树：无 gitlink、无私有远端、无凭证/私有路径/内部部署配置；每个公开仓带 `SOURCE_MAP.json` 记录内部源 SHA、源/投影 tree 摘要与转换摘要，且不包含自身 public commit SHA。
- 官网部署叶 `app-site` 在应用 catalog 声明 `source_visibility = "internal"`。官网源码、gitlink、远端和条目均留在内部治理树，官网独立通过 Woodpecker 部署至 EdgeOne。公共组件资产仍由 GitHub Actions 构建和发布。
- GitHub 与 Gitee 推送同一 commit 对象；Gitee 只镜像 GitHub Release 的原字节与 tag，不构建、不签名、不重新压缩、不覆盖冲突资产。
- 公共 tag 使用组件发行工作流声明的格式，见 [发行政策](RELEASE-POLICY.md)。领域仓不产生隐式领域版本。
- 普通用户路径不得依赖内部 Gitea、内部 CI 或私有网络；新增组件先进入内部领域 catalog，公开组件由投影器自动展开。

## 11. 工具与检查

- `python3 scripts/check-repo-conventions.py`：校验 active 仓最低文件集/AGENTS 标记/entry/catalog 一致性/无后代重复登记/叶子仓无子模块/无第二 catalog。
- `python3 scripts/check-layout.py --checkouts`：治理树、远端、路径、全局 ID、依赖 DAG 与固定 checkout。
- `python3 -m unittest discover -s tests/integration`：布局、影响分析、投影、公共脚本、对账与仓库规范测试。
- 公共投影由 `scripts/project-source.py` 生成并由 `scripts/public/verify-source-map.py` 校验（GitHub Actions candidate 工作流执行）；任何规则变更加测试，不删检查放行。

## 12. 例外与记录

任何偏离本规范的例外（例如临时 planned 实现、平台限制、无法运行的 strict/perf 门禁）必须在工单/ADR 中记录：原因、责任者、复查日期、退出条件；不得以"先这样"长期沉积。规范本身变更走根仓库 PR + Issue/ADR，并同步模板与检查器。
