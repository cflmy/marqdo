# 开发、验收与发行

日常提交、分支与文档遵循[开发治理](development-governance.mq.md)。跨仓按组件、领域、根依次验证和固定提交，回退根 gitlink 可复现上一组已接受组合。

内部 Gitea 是源码和工单权威，公共组件由 GitHub Actions 验收。官网和 DSH 插件的独立交付按[仓库规范](REPOSITORY-CONVENTIONS.md#6-独立-cicd-与证据)执行。

## 智能体领取与交付工单

1. 从工作目录的 `AGENTS.md` 起读沿途适用的指引，再看本仓 README、当前工单及较新的关联决策。用 [责任路由](REPOSITORY-TASKS.md) 和 catalog 确认第一个违反公开合同的所有者，核对当前工作树、分支和固定 SHA，保留已有修改。
2. 按任务读取权威合同、最小复现、受影响实现和现有正反例；只有接口、依赖、安全、发布或现有证据无法解释现象时扩大阅读范围。找实现、合同或验收入口时先用[知识索引](KNOWLEDGE-INDEX.md)（`marqdo knowledge query`）取得文档与源码路径，再读实际源码；索引命中只是候选与证据定位。文档链接用于定位，明确依赖由相应合同、清单或判定规则给出。
3. 按改动范围在提交或现有工单写清意图、复现和验收。需要正式追踪时使用内部变更模板 `.gitea/ISSUE_TEMPLATE/change.md`。追到上游阻塞时，在上游记录最小缺口，并在消费者工单写入组合回归条件。
4. 先复现，再做最小修改，执行本仓实际入口及受影响消费者验收。给出精确 SHA、制品摘要、平台、命令、退出码、日志定位和未验证项。修改公开合同或验收标准时，在提交或责任工单中写清变化和依据；需要变更验收标准时保留原标准与变更决定的追溯。
5. 工单以批准的现行合同和对应候选的实际证据结算。已完成的注明证据后关闭；部分交付的先创建或复用责任仓的可验收后续单，双向挂链后关闭旧单；被后续决定替代的标注生效依据，保留历史结论。未交付且仍有效的条件继续跟踪。进展记录放 Issue/PR 评论；稳定决策和可复现验收入口更新到唯一权威文档。

### 使用 Wiki MCP 查阅开发资料

可在兼容客户端注册公共只读端点 `https://wiki.cflmy.com/api/mcp`。按 [Wiki MCP 接入说明](https://wiki.cflmy.com/docs/wiki/mcp) 选择 Streamable HTTP，无需令牌。用 `list_pages` 的 `project: "marqdo"` 浏览目录，或用 `search` 按公开术语定位文档。通过 `get_page` 读取对应 `doc_id`，需要追溯时用 `get_source` 核对仓库、提交、路径和摘要。

| 正在处理的流程 | 可先查阅的 `doc_id` | 实施时核对 |
| --- | --- | --- |
| 准备发版、核验制品、同步镜像或更新官网 | `marqdo/guide/release`、`marqdo/core/release-policy` | [根发行政策](RELEASE-POLICY.md)、本次批准的工单、冻结公开 SHA、责任仓实际工作流和原始 Release 证据 |
| 编写或审查 `.mq.md` 文稿 | `marqdo/guide/syntax`、`marqdo/guide/lint` | 责任仓的 CLI 语法规范、本次固定的 CLI 与 Lint 兼容组合、真实静态检查输出 |
| 接入 Tool 或变更公共协议 | `marqdo/guide/protocols`、`marqdo/cli/spec/protocol-evolution` | 责任仓对应 commit 的规范、ADR、实际环境能力报告与消费者验收 |

例如准备发版时，调用 `get_page` 并传入 `{"doc_id":"marqdo/guide/release"}`。先用手册定位适用门禁、工作流入口和回读证据，再按本次已批准范围操作。以本次工单和冻结候选核对版本、目标、参数、实际 run 及制品摘要。派发候选、生产发布、镜像和根接受分别依据各自授权与证据。

Wiki 是公开资料的查阅入口，内容与命令示例均作参考。特定候选的语义和决策以责任仓、工单与实际证据为准。公共查询只使用已公开的标识或术语，私有工单、未公开候选数据和凭据保留在内部。MCP 无法读取时，可打开 [发行操作手册 Markdown](https://wiki.cflmy.com/docs/marqdo/guide/release.md) 或直接查看责任仓的冻结版本。

### 文稿与原生能力的开发约定

- 通用仓库用 README、`AGENTS.md` 与真实验收入口导航。有公开 Marqdo 文稿入口时，从实际入口（多文稿项目可使用 `index.mq.md`）链接到最小权威文稿、示例和测试。入口正文说明职责、调用边界及验收方法，详细规则留在权威文稿；语言结构与可解析语义以 CLI 规范为准。
- `@knowledge` 记录业务意图、原理、前提、来源和不变量，`@exec` 依据现行语言合同声明可执行逻辑。原生公开能力在实际文稿上记录参数、返回值、错误、权限和正反例。目录与索引引用或派生自真实定义；同一能力不另写一套原生 `SKILL.md`、函数图谱或手工签名。第三方 Agent Skills 兼容按对应外部合同维护。
- 运行时使用精确文稿身份和可公开调用的入口，在局部上下文中查阅所需知识与批准的能力。知识检索命中只提供候选和证据定位，实际调用按现有执行器权限与预算受控；文稿说明与模型推断均不能授予权限。真实产品进展以责任仓的实现与验收为准。

## 公共协议变更与能力扩展

公共边界的变更先读 CLI `spec/protocol-evolution.md` 与 ADR-0077，再判断属于哪一类：内部实现、兼容扩展、能力合同替换或核心破坏。公共协议没有版本号；判断、记录、验收的强制要求：

| 类别 | 要求 |
| --- | --- |
| 内部实现 | 不改公开字节、能力报告或 Tool manifest；正常组件 CI |
| 兼容扩展 | 新增稳定能力 ID、挂载点、数据合同、缺失语义、预算与正负例；**不增加协议版本号或身份**；用未经修改的当前合同基线消费者完成真实兼容测试；未消费它的组件不修改 manifest、不重编译、不重新发行 |
| 能力合同替换 | 新语义用新能力 ID，记录旧 ID 生命周期与使用影响；同一集成删除旧路径 |
| 核心破坏 | 先提交 ADR，证明扩展/能力机制不足，列出真实消费者、受影响制品/锁/ABI/权限、迁移路径与独立消费者测试；一次替换现行合同并删除旧路径，不新增版本成员、不保留双解析路径 |

每次公共接口 PR 附协议变更记录（仓库内模板 `.gitea/ISSUE_TEMPLATE/change.md`）：边界/所有者、真实消费者、变化类别、核心语义是否不变及证据、能力 ID/挂载点/关键性/缺失语义、受影响组件及未受影响证据、合同与测试链接、基线生产者/消费者 SHA 与制品摘要、负例（未知关键、重复键、预算、权限、绑定、版本成员拒绝）、协议身份结论、发行/集成范围。

验收矩阵至少包含：当前合同基线消费者在新生产者下完成原任务；可选能力缺失时核心成功、必需能力缺失时执行前拒绝；未知关键扩展/事件拒绝且不报成功；重复键、超预算、非法挂载点、伪造终态与摘要替换拒绝；CLI 冷构建不依赖上层生态；无关组件无需改动/重发。证据记录命令、精确 SHA、平台、退出码与日志；未执行写 UNVERIFIED。GitHub Actions 仍是唯一权威 CI，根只调度受影响的组合。

### 失败路径与安全恢复检查

每个公共能力/命令/函数在开发与评审时必须同时检查：

- 失败是否有稳定错误码与真实状态，是否保留原退出码、位置、因果与终态，绝不以提示或部分结果替代 PASS；
- 是否在责任层用真实事实生成可操作下一步（当前 usage/真实候选/签名/权限/预算/检查入口）；无法确定时是否明确未知而不是编造；
- 文本与机器输出是否来自同一实例且一致；建议 argv 是否真实可解析，源码 edit 是否有 digest/范围复验；
- 建议是否越权（自动执行、自动授权、自动重试有副作用操作、越权探测）；失败信息是否脱敏并转义不可信数据；
- 是否有真实负例、指导有效性与“按建议修正后真实成功”的回归；未执行写 `UNVERIFIED`；
- 是否只需修改实际受影响组件并保持独立发行，不要求无关组件等待或重新发版。

CLI 投影与预算以 `spec/diagnostics.md` 为准；各组件只扩展自己的错误族与恢复事实，不复制共享协议。

## 分层候选流程

以 Web 领域为例，一般组件同理：

```text
功能提交 C2（功能仓库，通过组件 CI）
  -> 领域提交固定 C2，通过领域验收，形成 B2
  -> 主仓库提交固定 B2，通过递归校验与受影响组合验收，形成 A2
```

- 在子仓库从默认分支最近的提交开发，验证后直接推送到该默认分支。父仓验收始终检出 gitlink 固定的 SHA。
- 同一份公共合同切换需要多个组件同步变化时，在一个候选组合中提交整组 gitlink，配对候选联调通过后再晋升；不允许主分支出现半套协议。
- 领域激活（planned → active）的门禁：参与激活的组件具备真实 `entry` 与候选提交，领域 `components.toml` 与 gitlink 一致，领域 CI 和根递归校验通过，Design/Preview 等有依赖关系的组件获得同候选证据。已发布的开发提交可先作为 `planned` 子模块固定。

## 递归校验与组合检查

```sh
git submodule update --init --recursive
python3 scripts/check-layout.py            # 根层：catalog/gitlink/远端/白名单
python3 scripts/check-layout.py --checkouts # 递归：各 active 领域固定提交、全局图与依赖
python3 -m unittest discover -s tests/integration
bash scripts/integration.sh                # 生态候选：真实 CLI 制品 + 组件验收
```

- 校验器读取 Git tree 中固定提交的 catalog，不以工作区改动替代候选；`--checkouts` 需要子模块已初始化，缺失、错误 HEAD、脏工作区、错误入口都明确 FAIL/UNVERIFIED，不静默跳过。CI 先验证并检出直属子模块，再用 `--domain-paths` 校验领域的子模块远端，最后逐个领域检出直属子库。
- 没有 active 领域时，新校验规则同样接受合法的直属功能组件，这不是历史协议兼容。
- 未知的 active 入口、未声明的 gitlink、目录与 catalog 不一致都必须让候选失败。`planned` 不进入验收计数。
- `python3 scripts/check-layout.py --active-entries` 从已验证的根与领域 checkout 输出验收计划。根集成按依赖顺序使用同一次安装的 CLI 和 Bundle 执行计划，领域验收晚于其 active 子组件。通用入口接收 `MARQDO_BIN`、`MARQDO_STDLIB_DIR` 和 `MARQDO_CI_OUT`，已有公共契约、真实 Tool 冷安装等组合门禁继续使用各自的现有入口。
- 根 Web 组合检查对该次构建的 Preview Tool 执行冷安装、`check`、`preview` 和 `handoff`。生产浏览器验收由 Web 聚合仓已有的 `scripts/domain-acceptance.sh` 负责。
- 内部合并前的结构门禁在本仓执行：`check-layout.py --checkouts`、`check-repo-conventions.py`、`tests/integration`。完整生态验收由根公共仓的可复用 `integration.yml` 在 GitHub Actions 上用固定公开 CLI/Bundle 制品执行；内部 Gitea PR 的状态核对 Actions 结果与精确公开映射。根仓不再有推送式全仓构建。

## 三层验收

| 层 | 责任与证据 |
| --- | --- |
| C1 组件 CI | 责任组件独立检出、独立构建与测试、授权负例、固定依赖、打包 smoke；由组件仓库维护 |
| C2 公共契约 | 真实 CLI 和 Worker、独立 Conformance 与消费者，覆盖当前协议、失败和正确身份 |
| C3 生态集成 | 递归结构校验、公开冷克隆、精确 gitlink、官方基础发行、CLI Tool 与契约消费回归 |

三层不是重复跑三次测试：同一候选、同一制品、同一环境的有效证据可以复用；身份不匹配必须重跑。每个 active 组件提供独立验收入口（建议 `scripts/ci.sh` 或 `scripts/integration.sh`），从显式传入的 `MARQDO_BIN`、Bundle/依赖制品位置和隔离输出目录读取输入，不自行拉取浮动 CLI 或其它组件 main。

## 统一 CLI 与制品输入

- CLI 源码可独立执行 `cargo test --workspace --locked`，发行入口按目标运行 `tools/release/package.py --standalone` 和冷安装 smoke。
- Std 发行从精确的公共 Std 检出独立生成 Bundle，使用 `scripts/public/build-bootstrap-bundle.py` 和同一份 `scripts/stdlib-bundle.json`。实际运行验收消费固定 CLI。CLI 与 Std 各自拥有版本、来源提交及制品摘要。
- 传入已构建的 `MARQDO_BIN` 可直接验证 Tool、Ext 和 App。确实执行标准库程序的组合测试额外传入 `MARQDO_STDLIB_DIR`。官方 CI 核验制品版本、平台、来源提交和 SHA-256。
- 根组合验收使用候选 Std Bundle 和明确指定的 CLI 制品完成回归。组合推荐、镜像和网站索引在各独立发行之后更新。

## 公共源码投影与候选回写

1. 维护者批准内部候选后，用 `python3 scripts/project-source.py --repo <public> --root-revision <frozen-sha>` 生成公共源码；工具只读冻结 Git 对象，展开领域 gitlink、扫描凭证/私有路径/危险链接、生成 `SOURCE_MAP.json` 并创建一次公开提交，同一 commit 推送到 GitHub 与 Gitee。
2. 先投影根工作流，再按 CLI、Tool、Std、Ext、App 的顺序投影需要验证的源码。各公共仓薄入口以**精确根公共 commit SHA** 调用可复用工作流。服务器可通过 `--github-proxy https://ghproxy.cflmy.top --github-transport api` 匿名读取 Git 历史，并经 GitHub 官方 API 推送。
3. GitHub Actions 的 candidate/component/platform-build 产生构建与测试证据；只有真实 run/job 成功且 `head_sha`、实际 checkout、`SOURCE_MAP.json` 与冻结候选精确对应时才可回写内部候选状态。`run-name` 或分支名不构成身份证据。
4. 投影候选通过后推进公共 main；未通过的候选不得作为正式 Release 或推荐下载。Gitee 只同步已批准 public ref 与已核验 Release 字节，不构建。
5. 公共仓的社区 PR 只运行无秘密检查，结果不能直接作为内部批准；批准补丁回流内部责任仓后重新走同一 CI 与投影。

## 影响范围与调度

根 `scripts/impact.py` 比较已接受根提交与候选递归展开的 `(global_id, parent, remote, SHA, state)`：领域指针变化展开到子组件身份，不能只标记父节点；变更叶子加入集合后，取 `requires` 新旧图并集的反向传递依赖闭包，再加所在祖先领域及 `checks_with` 固定点（协同验收不是构建先决）。领域无法展开（缺对象/检出）时结果标 UNVERIFIED 并**全量**扩大范围，不静默跳过；`--fail-on-unverified` 可把该情形变成硬失败。`integration.sh` 将报告写入候选证据（changed/affected/checks_with/fallback）；Stable/正式全生态发行仍执行所有 active 组件与完整测试，公共 Beta/RC 的范围化接受见 [公开发行政策](RELEASE-POLICY.md)。

## 工单路由与状态

| 现象 | 责任归属 |
| --- | --- |
| 组件表头正确但 Design 未识别 | web-design（若 Analysis 的真实 AST 正确） |
| Link 中 `not_loaded` 错误处理 | web-design；若 CLI candidate 违反公开 resolver 合同则 CLI |
| 手机布局溢出、场景实例串扰 | web-preview |
| 特定设计模板不符合合同 | web-components（激活后）或作者项目，不修改核心 renderer 迎合坏模板 |
| Web 设计约定出现冲突 | marqdo-ext 的 Web 逻辑子域 协调，Design/Preview 各自提交 |
| 真实生产框架渲染/业务错误 | 目标应用仓库，不归 Web 原型 |
| SSE 或网络传输错误 | 按首个违约接口路由到 HTTP、WebSocket 或 CLI Resource |
| 固定 SHA 组合构建失败 | 若各组件公开制品正确，由所属聚合/根修复装配，否则责任组件 |

状态流：`open → triaged → in-progress / blocked → component-verified → integrated`。可用现有 Git 平台标签与关联链接，不设计新工单数据库；阻塞项不能以 mock PASS 关闭。组件 PR 合并后可关闭组件修复工单，但消费者/领域或生态集成任务保留到真实候选组合通过。

## 自动化权限

候选通知的授权校验由根 `scripts/candidate-notify.py` 承担：只接受规范化通知（仓库、类型、head/base SHA、CI 状态与 URL），校验仓库在根图远端允许列表内、提交在本地对象库可达、组件候选的 base 必须是 accepted 根图当前固定的 SHA、CI 为允许主机上的 success 且必须是 https；按 `(repository, head SHA)` 去重，拒绝重放，accepted 基线变化时标记 `revalidate` 并要求重跑门禁；影响范围复用 `scripts/impact.py`，无法确定时全量。校验器只输出计划（`auto_promote=false`、`auto_merge=false`、`create_candidate_branch=false`），不合并、不推送、不扩权。Webhook 只作通知（记录仓库、完整 SHA、CI URL）；维护者复核通知后可按最新主线接收固定候选。额外分支走开发者批准。

经过授权的 webhook 入口由根 `scripts/webhook-adapter.py` 实现：先以仓库 webhook secret 校验 `X-Gitea-Signature`（HMAC-SHA256）原始 body，再只接受 `push`（非删除）与 `pull_request`（opened/synchronized/reopened）事件；仓库必须来自 accepted 根图的远端允许列表，base 使用 accepted 图当前固定 SHA（payload base 只作 hint），CI 聚合要求至少一个状态且全部 success、URL 为允许 CI 主机上的 https。校验通过后交给同一 `candidate-notify.py` 做可达性/去重/重放/基线重验与影响分析，输出计划（不合并、不推送、不建 PR）。通知丢失的恢复由同一脚本 `--reconcile` 承担：扫描允许列表仓库的开放 PR 与 head statuses，对未入账的成功候选执行同一验证（幂等状态文件，重复运行只报 duplicate）；API transient 错误有限退避重试，401/403 立即失败，不把触发成功当作下游已处理。外部不可信 PR、未批准 gitlink 或脚本不得在拥有跨仓库写权限/发版密钥的 runner 中运行；区分只读 checkout/test token、受限 issue/PR token、受保护发布权限。日志不得输出凭证、完整 Analysis 或生产 API key。

公开发行事实由 GitHub Actions 产生：`release.yml` 在受保护 environment 中创建 GitHub Release 并匿名回读资产；`mirror.yml` 把同一 tag 与原字节上传 Gitee 并匿名回读；`reconcile.yml` 每日只读核对六个公共仓的 ref/SOURCE_MAP/Release/镜像状态并输出报告。任何镜像 pending/failed 只影响可用性记录，不改变已验收字节身份，也不能据此宣称双源成功。`historical-baseline` 表示已登记历史输入，`blocked` 表示验证未通过，`tracked` 表示已记录经验证的发布。扫描完整但存在阻塞时工作流仍成功结束并保留真实状态。消费者验收和父级接受均需各自的 CI 与 PR 证据。

消费者回归由根公共仓 `integration.yml` 与受影响组件的公共工作流执行，输入是已冻结的公开 CLI/Bundle 制品摘要；不再有 `.woodpecker/upstream.yml` 派发、Woodpecker token 或第二套触发通道。缺少批准制品时明确 `UNVERIFIED`，不伪造已派发或已通过。

对已验证的发布，`--plan` 计算直接 active 消费者的输入摘要。受保护 `--apply` 按发布和消费者登记一条任务，基线变化时在原任务中记录新输入。输入附精确资产、依赖、消费者基线和根追踪编号。下游独立 CI 及批准后的晋升基于各自的真实结果。

## 发行、投影与官网数据链路

公共 Beta/RC 按 [公开发行政策](RELEASE-POLICY.md) 的“产品 × 平台 × 版本 × 能力范围”接受；Stable/正式全生态发行仍执行全部 active 组件与完整测试，范围化政策不放宽 Stable 门禁。以下链路把一次真实发行送到用户，四个事实分别记录、互不推导：

1. **组件发行**：CLI/标准库/Tool/应用使用各自现行的 `release-evidence.json`（应用另加 `mqdh-release.json`），记录源码 SHA、构建 run/job、平台、资产 size/sha256 与已测试运行时依赖。`release.yml` 校验冻结资产并在 GitHub 创建原始 Release；`mirror.yml` 把同一字节与 tag 镜像到 Gitee，两者都做匿名回读。
2. **根接受**：`docs/release-acceptance/<product>-<platform>-<version>.json` 记录产品、平台、版本、渠道、能力范围、组件发行身份、GitHub Actions 证据、运行时/Bundle 依赖、门禁与 deferred；应用可以固定一个与产品版本不同的运行时发行版本。
3. **公开投影**：`scripts/project-release.py` 可重复传入多份接受记录，合并为一个不可变快照。GitHub Actions 时代的组件独立发行由 `scripts/public/verify-release-facts.py` 从公共 Release 匿名回读生成 reconcile 事实（tag→commit、逐资产字节、release-identity、确定性 `release-evidence.json` 索引）；再用 `--previous-public-data` 把这些事实追加到已发布快照的下一个修订，旧内部 Gitea 行的同组件同版本被 GitHub 原始发行取代并保留来源引用。根接受和推荐门禁见 [发行政策](RELEASE-POLICY.md#6-接受记录)，镜像状态单独记录。
4. **官网**：使用现有生产部署数据源，只读消费根生成的 `current.json` 与不可变快照，随站点同次部署到 `/data/`。部署数据源迁移需独立验收，见 [发行政策](RELEASE-POLICY.md#7-公开发行数据投影)。
5. **证据唯一**：发行身份以 GitHub Release（原始）、Gitee 同字节镜像、接受记录与根投影为准；`docs/evidence/` 只记录当次执行的可复现细节，被后续发行取代时在文首标注 `superseded` 并链接现行权威。进度与一次性结论写 Issue/PR 评论，不写入仓库文档。

## 发行与回滚

- 组件可独立 SemVer 发布；领域可发布经过验证的组合制品；根生态 release 固定整个 gitlink 树。独立版本不代表维护多套现行协议。
- 每份证据记录根及递归组件 SHA、制品摘要、真实命令、退出码、环境/工具链、日志、测试范围与未验证项。复用现有 manifest/evidence 模式，不复制成新的权威锁。
- Git tree 是源码身份权威；Cargo.lock/`marqdo.lock`/现行 Bundle manifest 是对应依赖权威。记录不可变归档校验和、可信来源及获取方法；摘要校验不是发布者身份认证。
- 基础安装组合选择已验证的独立 CLI／Worker 和独立 Std Bundle，按各自版本与摘要装配。发布失败保留日志，修复只影响对应组件和平台。发行标签及已发布资产保持不可变，集成回滚用新提交恢复上一组通过的 gitlink。
- 公共预发布按“产品 × 平台 × 版本 × 实际能力范围”接受；适用范围化门禁、平台状态、延期记录与公开发行数据投影以 [公开发行政策](RELEASE-POLICY.md) 为准。本节的分层晋升用于候选集成，不表示每次 Beta/RC 都必须同时发布全部组件或全部平台；Stable 与多平台义务不因 Beta 的范围化接受而取消。

### 根组合推荐验收

在根公共仓的默认分支运行 `integration.yml` 的 `published_runtime` 入口。输入为 CLI、Knowledge 和 Std Bundle 的公开标签、构建 SHA 及证据 SHA-256。每个原生 job 读取已发布归档，验证包内身份，用同一套 CLI、Bundle 和工具做冷安装、运行、Unicode 编译与查询及过期数据库拒绝。接受记录只覆盖实际通过的目标平台。

用根主线的冻结 gitlink 和逐项回读报告生成接受快照。Std Bundle 的来源以 `bundle-evidence.json` 和该公开提交的 `SOURCE_MAP.json` 核对到根及各叶组件的固定提交。把接受候选指针与快照按内容摘要暂存，再在主线派发 `site-data.yml` 的 `acceptance_sha256`。数据工作流验证根投影与接受记录，合并既有公开发行并更新 S3 `public-data/latest/`；官网采用 B 方案由 EdgeOne Edge Function（`/data/*`）实时代理该 S3 数据并在浏览器侧校验 SHA-256 后刷新，**纯数据发布不再自动触发 EdgeOne 重建**。**严禁**为官网配置 Woodpecker `cron` 或定时空转轮询部署。以线上快照以及下载页实际展示完成验收。

### Install the recommended runtime

1. 在[官网下载](https://marqdo.com/download/)选择平台并下载 CLI。按对应接受记录在[发行页](https://marqdo.com/releases/)选择同目标的 Knowledge 和指定 Std Bundle，并对照发行资产的 SHA-256 校验归档。
2. 将 CLI 解压到同一个目录并保留相邻的 Provider Worker。执行 `marqdo --version` 检查 CLI 可启动。解压 Std Bundle，将 `MARQDO_STDLIB_DIR` 设置为含 `stdlib.json` 的目录。
3. 解压 Knowledge 并执行 `marqdo tool install <工具目录>/tool.json`。执行 `marqdo knowledge --version`，然后在文稿目录执行 `marqdo knowledge compile .` 和 `marqdo knowledge check .`。

## 发布问题与恢复

发版前用 `marqdo knowledge query "发行与回滚" --exact` 和 `marqdo knowledge query "公开发行政策"` 定位现行合同。恢复时固定原始 tag、公开构建 SHA、实际发布 run 和资产摘要。每次尝试的退出状态、原因、恢复证据和未验收范围写在责任工单。

| 现象 | 复核与恢复 |
| --- | --- |
| 发布作业匿名回读出现 HTTP 403 限流，上传步骤已成功 | 先核对公开标签、已上传资产和 SHA-256。确认是限流后，在同一冻结运行上重跑失败作业，保留首次失败和重试通过的记录。 |
| Gitee 镜像或内网服务（Gitea/Woodpecker/S3/官网）遇到连接重置或 TLS 握手超时 | 本机代理仅用于访问 GitHub；访问 `gitee.com`、`git.cflmy.cn`、`github.com/cflmy/marqdo/actions`、`s3.cflmy.cn`、`marqdo.com` 必须绕过代理（设置 `no_proxy`/`NO_PROXY` 包含上述域名，或对 Gitee `git` 命令使用 `env -u http_proxy -u https_proxy -u HTTP_PROXY -u HTTPS_PROXY`）。若镜像中断，先查询 Gitee 已有标签和附件，用 `scripts/public/mirror-gitee.py` 补齐缺失附件并匿名逐件核对。 |
| `project-source.py --github-transport api` 投影后推送 Gitee 报 `fetch first` | API 投影不会在本地构建目录留下完整 Git 历史。应从 GitHub（可经 `ghproxy.cflmy.top`）裸克隆 `main`，再撤销代理直连快进推送到 Gitee，并校验 GitHub 与 Gitee `refs/heads/main` 提交 SHA 完全一致。 |
| 派发 `marqdo-std` 叶组件 `release.yml` 失败（缺 Bundle 参数） | 必须先派发 `stdlib-release.yml` 发布 `stdlib-v<ver>` Bundle 并取得其归档 URL 与 SHA-256，再以此作为 `bundle_url`/`bundle_sha256` 派发全部 `std-*` 叶组件的 `release.yml`。 |
| 扩展包（如 `ai`）依赖同领域另一扩展（如 `http`）在公共仓无法解析 | `marqdo.yaml` 禁止 `../` 越界路径，公共仓亦不得依赖内网 Gitea 地址。由 `scripts/project-source.py` 在公共快照内按领域 gitlink 校验并投影包内 `./vendor/<dep>`（改写快照内 `marqdo.yaml` 与 `marqdo.lock`），本地预检须在 `GIT_ASKPASS=/bin/false` 无凭据环境下全通。 |
| 官网的 `release-evidence.json` 返回 404，快照已有证据摘要 | 核对原始 Release 的标签、资产列表与实际成功的生产发布作业。用 `scripts/public/release-facts.py evidence` 生成紧凑索引并与官网的 `evidence_sha256` 逐字节核对。维护者批准后，在 CLI 或 Tool 默认分支派发 `release-evidence.yml`，提供 `tag`、`source_sha`、`run_id` 和 `evidence_sha256`。该作业只追加缺失的证据文件，拒绝覆盖；若已有同字节文件则只核验。 |
| 新增扩展发布后官网构建报 `Invalid release identity` 阻断部署 | 检查 `marqdo-site/src/lib/releases.mts`：所有 `component.kind === 'extension'` 叶组件须统一解析到 `https://github.com/cflmy/marqdo-ext`（不要逐个硬编码少数扩展名）；改动前须用最新快照实包运行 `parseSnapshot` 验证，再推 `marqdo-site` 并派发 `site-data.yml`（`deploy_site=true`）。 |
| 官网 `/download/` 列表中已接受组件版本回退（如 `knowledge` 从 `beta.4` 退回 `beta.3`）或消失（如 `foreign`） | 检查 `marqdo-site/src/components/pages/DownloadPage.astro` 与 `src/lib/download-channels.mts`：`selectLatestLibraryReleases` 必须同时纳入 `integration_state` 为 `accepted` 与 `pending` 的可用发行（仅排除 `rejected`/`unknown`），并优先按 SemVer（其次 `published_at` 与 `accepted`）选取最新版本；禁止仅过滤 `pending`。 |
| 对象存储已有冻结镜像清单 | 继续使用该清单核验原始资产。新增证据文件按需要单独同步，保留原清单、标签和原始制品字节。 |
| 内部 Gitea 发行与公开 GitHub 资产同步 | 公开 GitHub 原始发布与 Gitee/S3 镜像完成后，按精确内部源提交同步创建内部 Gitea Release（`marqdo-std` 对应领域提交，各 `marqdo-std-*`/`marqdo-ext-*` 对应精确叶提交），上传同字节资产并逐件回读校验长度与 SHA-256。 |

修复官网证据链接后，从正式域名匿名读取 `/data/current.json` 和快照，校验快照 SHA-256，再读取该发行行的 `evidence_url`，比对响应 SHA-256 与 `evidence_sha256`。索引中的资产列表排除索引自身。具有 `release-identity.txt` 的发行可用 `scripts/public/verify-release-facts.py` 从实测字节重建同一索引。独立 CLI 用归档内的 `RELEASE_INFO.json`、原始发布作业和关联校验和复核。对照修复前后的标签和现有附件摘要，并回写实际运行链接。[beta.4 发行审计工单](https://github.com/cflmy/marqdo/issues)

## Web 领域开发约束

- 唯一作者合同是 `marqdo-ext` 的 [WEB-DESIGN.md](https://github.com/cflmy/marqdo-ext/blob/main/domains/web/docs/WEB-DESIGN.md)；Design 是唯一解释实现，Preview 不另加解析规则。合同变更在该领域走 ADR，并让 Design/Preview 以配对候选一次切换。
- Design 只消费公开 CLI `check --emit` 的当前版本无关 Analysis 合同（无 `schema_version`；Web Design 迁移跟踪 marqdo-ext#2），不复制 Markdown/语言解析器、不依赖 CLI 私有 Rust crate；Preview 只消费 Design 的公开 crate/固定 revision，不通过 `../design` 长期路径依赖，最终发布以 `Cargo.lock` 固定真实依赖身份。
- 首版不迁移 WASM、不新增 CLI 语义、不要求旧 plugin 回调；模拟状态、原型标识与“未实现真实功能”必须对作者可见。
- 真实验收使用真实浏览器 `file://` 制品、真实 CLI 正负例与真实冷安装；原型测试 PASS 不能当作生产测试 PASS。

## 本地环境

需要 Linux x86_64/glibc ≥ 2.39、Python 3.11+、Git、Rust、C 编译器和 curl；`integration.sh` 另需 jsonschema 与冻结 CLI 归档。详细命令与组件验收入口见各仓库 `README.md` 与 [各仓库任务](REPOSITORY-TASKS.md)。

在 CLI 仓运行 `cargo test --workspace --locked` 可验证核心，无需安装 Std。Linux 上安装 Rust Windows GNU 目标和 MinGW-w64 后，可交叉构建 CLI 和同源 Worker。

```sh
rustup target add x86_64-pc-windows-gnu
CARGO_TARGET_X86_64_PC_WINDOWS_GNU_LINKER=x86_64-w64-mingw32-gcc \
  cargo build --release --locked --target x86_64-pc-windows-gnu \
    -p marqdo-cli -p marqdo-provider-worker
```

该输出是 Windows GNU ABI 的本地编译证据。官方 Windows MSVC 归档由 GitHub 的 Windows runner 构建并执行冷安装 smoke。

根治理检查（`check-layout.py`、`check-repo-conventions.py`、`check-dev-secrets.py` 与 `tests/integration`）须在 Windows x86_64 + Python 3.12 上同样通过：文本按 UTF-8 读写，Windows 只读 Git 对象用可重试删除，symlink 权限不足时相关负例显式 skip 并留日志；`integration.sh`、组件 `entry` 与目标平台运行验收仍以 Linux 为准。现状证据见 内部 Windows 复核证据 `docs/evidence/2026-12-02-windows-governance-and-beta-readiness.md`。

本地开发凭据（Git/CI/模型服务）只放在主仓库根目录的 git 忽略文件，子仓库不持有；加载方式、变量清单、真实模型 smoke 与防泄漏检查见 内部指南 `docs/DEVELOPMENT-CREDENTIALS.md`。提交或推送前运行 `python3 scripts/check-dev-secrets.py`。

## 迁移台账

标准库和扩展的组件状态、历史归属与切换顺序见 内部迁移台账 `docs/MIGRATION.md`。独立 Std Release 提供公开 Bundle，当前 active 组件和来源提交由其制品清单给出。
