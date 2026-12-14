# Marqdo 维护指引

开发、合并、候选验收和发布统一走各仓库现有默认主分支（如 `main` 或 `master`）。如无必要，不得新建分支。确需新建时，先向开发者说明原因和拟用分支，取得明确授权后再创建。验证通过的提交合入责任仓默认主线。公共源码由投影器更新对应默认分支，发行证据绑定该分支上的精确提交。

按[开发治理](docs/development-governance.mq.md)记录验收。持久知识更新到现有权威 Marqdo 文稿，临时过程记录留在工单或忽略目录。

1. 先读 [智能体领取与交付工单](docs/DEVELOPMENT.md#智能体领取与交付工单)，用 [责任仓库](docs/REPOSITORY-TASKS.md)、[架构](docs/ARCHITECTURE.md) 与 catalog 确定唯一所有者。查询代码、合同、工单入口或验收证据时，优先用知识编译生成的索引执行 `marqdo knowledge query`。按命中的来源路径核对现行规范、源码及实际 CI 证据。索引过期时按 [知识索引](docs/KNOWLEDGE-INDEX.md) 重编译并重查，缺少命中时沿责任仓文档缩小搜索范围。
2. 保留工作区已有改动。在责任仓围绕工单的最小复现、权威合同和验收修改；涉及公共语言语义在 CLI 走 ADR，Web 作者语义只在 [marqdo-ext 的作者合同](https://github.com/cflmy/marqdo-ext/blob/main/domains/web/docs/WEB-DESIGN.md) 走 ADR，Design/Preview 同候选验证。
3. 组件独立 CI 与 C2→B2→A2 组合晋升分别记录。先推子仓，再更新精确 gitlink。公共组件以 GitHub Actions 的实际 run/job 和公共投影身份为验收证据。
4. Web 原型遵循现有语言与作者合同：解释有限、确定、离线。生产业务与真实网络、数据库、认证归目标应用；禁止新增 Web 核心语法、复制解析器、注入 HTML 或业务 JS。
5. 发行合同及独立发行、根接受、镜像、官网投影边界见[发行政策](docs/RELEASE-POLICY.md)，失败恢复见[发布问题与恢复](docs/DEVELOPMENT.md#发布问题与恢复)。准备发版时可按[使用 Wiki MCP 查阅开发资料](docs/DEVELOPMENT.md#使用-wiki-mcp-查阅开发资料)读取操作手册，再核对本次工单、冻结候选与实际工作流。验收命令与结果写在提交或责任工单。

## 公共协议长期演进（强制）

任何新增公共能力，先检查现行稳定核心与显式扩展点，再决定是否新增合同。公共协议**不使用版本号**：每个边界只有一套现行合同和一个稳定身份（如 `marqdo.analysis`、`marqdo.observation`、`marqdo.cli-tool`），没有 `schema_version`、`api_revision`、`generation` 或递增 revision（发行/索引等治理数据记录自带的 `schema_version` 由各自校验器所有，不属于公共协议；见[架构](docs/ARCHITECTURE.md)的豁免边界）。产品 SemVer 只表示发行与依赖锁；能力身份表达可独立消费的语义。普通能力增长只新增命名能力，不改变协议身份，不得要求无关组件修改、重编译或重新发行。

公共核心语义、必需字段、来源摘要、权限、生命周期及值类型严格校验；未知非关键扩展在合法挂载点和预算内可忽略，未知关键扩展必须拒绝相关操作。扩展具有稳定身份、唯一所有者、数据合同、缺失语义和正负例，不能覆盖核心、授予权限或引入隐式执行。版本化的旧制品必须被当前校验器明确拒绝并给出“用当前 CLI 重新生成”的指引，不得保留双读取器、探测链或旧解码器。

能力声明必须真实：能力报告 `{features}` 来自当前构建与安装事实；消费者只要求实际需要的能力，不得猜测产品版本、探测历史协议、维护旧解码器或自动降级。若必须改变核心语义，先证明现有核心/扩展/能力机制不足并提交 ADR，记录真实消费者、迁移路径和独立消费者测试；一次替换现行合同并删除旧路径，不得新增版本成员或静默破坏合同，也不得把普通功能包装成新协议。

新增可选扩展必须用未经修改的当前合同基线消费者做真实兼容性验收，并验证未知关键拒绝、重复键、资源预算、版本成员拒绝与安全边界。CLI 独立构建发行，下游按固定候选独立适配与发行，根组合验收不成为反向依赖。持久规则由 CLI `spec/protocol-evolution.md`、`ADR-0077` 及对应 ADR 所有；根只维护治理要求，各仓只链接权威规范并补充自己的独立能力合同，禁止另建第二套现行协议。

## 可操作诊断是第一设计原则（强制）

任何新增或变更的公共能力，必须同时设计成功、失败与安全恢复路径。错误必须说明发生什么、为何发生、可用事实与下一步；优先给真实可用的命令、参数、签名、候选或安全检查入口。无法确定就明确说明，禁止编造修复。保留稳定错误码、真实失败状态、退出码、位置与因果；提示不能自动授权、放宽隔离或执行猜测，也不能把失败变成成功。

诊断在责任层用真实事实构造：参数层掌握 argv/usage，前端掌握 AST/符号/签名，Runtime/Host 掌握权限/预算/副作用，组件掌握领域约束。共享模型只在低层定义一次（CLI `spec/diagnostics.md` 与 `marqdo.diagnostic.guidance` 能力）；文本与机器输出是同一实例的投影，`hints` 不是第二权威。新增错误须有真实负例、指导有效性（建议 argv 可解析、edit digest 可复验）和成功回归；仅有错误码或让调用者反复猜测不属于完成开发。

CLI 基础诊断零生态依赖；Std/Ext/Tool/App 通过各自既有公开边界表达领域诊断，不复制 CLI parser、不逆向依赖、不另立错误协议。完整原则与责任分层见 [可操作诊断第一原则](docs/DIAGNOSTICS-PRINCIPLE.md)。

## 生态仓库开发规范（防膨胀，强制）

本文件与 [docs/REPOSITORY-CONVENTIONS.md](docs/REPOSITORY-CONVENTIONS.md) 共同约束所有仓库；后者是仓库组织、准入、最低文件集、AGENTS 模板、CI/发布/晋升与防膨胀清单的详细规范。做任何跨仓、建仓、激活、拆目录、加合同/清单/发布线之前必须先读它。

- **禁止膨胀**：不为单个功能/页面/算法/实验建仓；不建空壳/镜像/docs-only 仓；治理树最多两级 gitlink；禁止第三级、重复 catalog、第二套 contract/manifest/lock/parser/发布服务。
- **每个 active 仓最低集**：README、AGENTS.md（含 `<!-- marqdo:repo-conventions v1 -->` 与根规范链接）、真实 `entry`、正反例、可复现证据、独立 CI；planned 仓库不登记 entry、不批量生成模板、不计完成率，激活时补齐。
- **单一事实源**：源码组合=gitlink+.gitmodules（内部）与 `SOURCE_MAP.json`（公共投影）；职责/依赖=catalog；依赖=各仓锁/manifest；发布=GitHub Release/tag 与 Gitee 同字节镜像；CI=GitHub Actions 真实 run；推进=Issue/PR。不手工维护“最新版本表”。
- **四种事实分开**：组件 CI 通过、release 发布、消费者接入、父级接受互不推导。晋升固定顺序 C2（组件）→ B2（领域）→ A2（根），先推子仓再更 gitlink，父级 PR 不夹带子仓源码。
- **证据纪律**：记录 SHA、制品摘要、平台、命令、退出码、日志范围；未运行写 `UNVERIFIED`；不伪造 entry/版本/CI/PASS/发布资产；不提交密钥或构建产物。同一事实只保留一处权威，过程性记录进 Issue 评论；被取代的证据文档按时间线标注 `superseded`，不并列维护两套现行结论。
- **检查入口**：`scripts/check-repo-conventions.py`、`scripts/check-layout.py --checkouts`、`tests/integration`、`scripts/public/verify-source-map.py`；GitHub Actions candidate 阶段强制执行，规则变更必须同步测试与模板。
- **公共投影纪律**：公共仓只能由 `scripts/project-source.py` 生成；禁止手工编辑、禁止私有 gitlink/凭证/本地路径泄漏；GitHub 与 Gitee 必须同一 commit；Gitee 不得构建或覆盖不同字节。
- **本地远端**：根 submodule 指向四个领域聚合与 cli；仓库改名后同步更新本地 `origin`，不保留指向已删除镜像仓的 remote。
