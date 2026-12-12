# 架构与所有权

Marqdo 的**内部源码权威**是自建 Git（内部地址不对公共开放，公共源码见 GitHub 原始仓与 Gitee 同字节镜像）；**唯一权威 CI/CD 与官方制品生产平台**是 GitHub Actions；**公共源码与发行分发**由 GitHub（国际）与 Gitee（国内镜像）承担。Woodpecker 已退出生产与候选验收流程。本文定义三种粒度彼此独立：

- **开发治理粒度**：内部多仓，每个组件拥有唯一实现、测试与缺陷责任。
- **公共源码粒度**：领域聚合快照，用户无需内部 Gitea 凭证即可获取完整可构建源码。
- **发行粒度**：每个可发行组件独立的 SemVer、Tag 前缀、证据与制品；GitHub 原始 Release，Gitee 同字节镜像。

## 三种关系，不得混用

| 关系 | 表达载体 | 用途 | 约束 |
| --- | --- | --- | --- |
| 治理树 | 根/领域 `.gitmodules` + Git tree gitlink + 每层 `components.toml` | 源码归属、父级与提交身份 | 每个组件只有一个父级；全局 ID 与权威远端唯一；Gitlink 是提交身份唯一权威，`.gitmodules` 是权威远端唯一记录 |
| 构建/制品依赖 DAG | `requires` 与真实 package/Cargo/Tool/Bundle 依赖 | 编译、打包、发行装配顺序 | 可以跨治理树；必须有向无环；聚合节点不是可被程序 import 的包 |
| 协同验收关系 | `checks_with` | 跨组件测试与消费者回归 | 不是安装依赖；允许互相测试；调度固定点必须去重且不得互相等待形成死锁 |

组件关系不能由目录物理位置推导，也不能把兄弟仓库的源码路径当作公开依赖。`requires` 只表达真实直接构建或制品依赖，禁止把计划假想写成实际依赖。

## 公共协议演进与能力契约

每个公共边界（Analysis、Observation、CLI Tool、环境报告、诊断对象）只有**一套现行合同、一个稳定身份、一个生产者、一条解析路径**。公共协议**没有版本号**：

- **产品版本**（SemVer）只表示发行与依赖锁，不选择解析器；
- **协议身份**（`marqdo.analysis`、`marqdo.observation`、`marqdo.cli-tool`、`marqdo.environment`、`marqdo.diagnostic`）命名唯一现行合同，制品不携带 `schema_version`、`api_revision`、`generation` 或递增 revision；
- **能力身份**（如 `marqdo.diagnostic.guidance`）表达可独立消费的语义；普通能力增长只新增身份与测试，不改变协议身份，不要求无关组件迁移或重新发行。

Value Wire、插件 C ABI、Provider manifest、package lock、Markdown profile 保留各自独立的布局/格式标识；它们不是协议代际，也不用于协议协商。根治理/发行记录（`docs/release-acceptance/*.json`、公共快照、reconcile 报告、`SOURCE_MAP.json` 等）是各自校验器所有的版本化数据制品，其 `schema_version` 不属于公共协议，也不参与协议协商或兼容读取。扩展使用唯一有界 wrapper（挂载点白名单、`{critical,data}`、稳定命名、预算）；核心字段严格校验，未知非关键扩展可安全忽略，未知关键扩展必须拒绝相关操作。能力报告来自 CLI 当前构建/安装事实（`inspect --environment --json`，形如 `{features}`），Tool manifest 只用“协议身份 + 精确能力列表”声明真实依赖，不允许版本猜测、协议探测或旧解码 fallback；版本化旧制品明确拒绝。

权威规范与决策在责任仓：CLI `spec/protocol-evolution.md` + ADR-0077（取代 ADR-0075 的代际模型）；各组件只引用并补充自己的独立能力合同，根不建立第二套协议、注册服务或运行时。能力扩张的影响范围、基线兼容矩阵与独立发行规则见 [开发流程](DEVELOPMENT.md#公共协议变更与能力扩展)；可操作诊断作为同一模型的首个官方能力，见 [诊断第一原则](DIAGNOSTICS-PRINCIPLE.md)。

## 可操作诊断与安全恢复

错误是公共接口的一部分。每个公共能力同时拥有成功、失败与安全恢复路径：诊断在责任层由真实事实（argv/usage、AST/符号/签名、运行时权限/预算/副作用、领域约束）构造，保留稳定错误码、真实失败状态、退出码、位置与因果；结构化指导以非关键能力 `marqdo.diagnostic.guidance` 投影到 Analysis diagnostics、Observation `run.failed` 与 CLI 文本/机器输出，文本 `hints` 只是同一实例的简短投影。

建议不是授权：诊断不能修改文件、下载组件、执行 Shell、授予权限或自动重试；`argv` 是进程参数数组，源码 edit 绑定当前 digest，未知副作用不自动重放。不可恢复时说明安全停止与报告入口；无法确定修复时明确未知，禁止编造。CLI 基础诊断零生态依赖，各组件复用既有公开错误边界而不复制 parser 或建立第二套协议。原则、分层与验收见 [可操作诊断第一原则](DIAGNOSTICS-PRINCIPLE.md)，CLI 投影合同见 `spec/diagnostics.md`。

## 内部治理树（最多两级 Gitlink）

```text
marqdo                          # 根：治理 / 发行索引 / 公共投影 / 工作流合同
├── cli/                        # marqdo-cli，直属核心功能仓（core，release=base）
├── stdlib/                     # marqdo-std 领域聚合（domain，release=base）
│   └── core/ collections/ data/ text/ encoding/ io/ fs/ net/ system/
├── extensions/                 # marqdo-ext 领域聚合（domain，release=none）
│   ├── math/ linalg/ quantum/ http/ websocket/ ai/ mcp/ crypto/ ...
│   ├── web-design/ web-preview/         # 原 Web 领域功能仓，直接归属 Ext
│   └── domains/web/                     # Web 作者合同与组合验收（逻辑子域，不是 gitlink）
├── tools/                      # marqdo-tool 领域聚合（domain，release=none）
│   └── view/ knowledge/ prove/ lint/ conformance/
└── apps/                       # marqdo-app 领域聚合（domain，release=none）
    ├── harness/                # marqdo-app-harness，kind=app，release=optional
    ├── site/                   # 官网部署
    ├── dsh-cflmy-wiki/          # DSH 只读 Wiki 接入
    └── dsh-marqdo/             # DSH 用户级 Marqdo 环境
```

- **根**只登记 `cli` 与四个领域聚合；领域后代只在领域仓库自己的 `components.toml` 登记。根不再直接登记标准库、扩展、Tool 或应用叶。
- **领域（`kind = "domain"`）**：工程治理角色，不是语言层也不是运行协议。领域仓库只登记直属子组件，可拥有 `components.toml`、`.gitmodules`、领域公共规范、跨组件集成测试、综合示例、发布装配脚本、ADR 与维护指南；禁止在其中建立 renderer、解析器、数据库驱动等生产实现，也禁止把子仓库源码复制进普通目录。领域 `requires = []`，`release` 为 `none`（普通领域）或 `base`（Stdlib Bundle 聚合）。
- **功能组件**：`kind` 仍为 `core/stdlib/extension/tool/test`，在责任仓库独立实现、测试和发版；`release` 与 `kind` 的对应关系不变（base/optional/none）。
- **应用（`kind = "app"`）**：ID 为 `app-<name>`、路径为 app 领域内的 `<name>`、`release = "optional"`。应用是产品消费者叶，只依赖 active 的 `core/stdlib/extension/tool` 叶组件，不得被其它组件依赖，也不进入基础发行。
- **唯一归属**：一个功能只有一个权威实现，一个组件只有一个治理归属，一个公共边界只有一套现行合同。已有仓库直接复用，不能因为命名不符创建重复实现。
- **`planned` 纪律**：已有仓库可以通过 gitlink 固定已发布的开发提交。尚无提交的仓库登记在 内部迁移台账 `docs/MIGRATION.md`。组件通过联合验收后才晋升为 `active` 并登记实际 `entry`。将直属组件迁入领域时，在同一根候选转移清单和 gitlink，保证一个组件只有一个父级。
- **聚合准入**：功能拆分须至少有一种独立价值（独立维护责任、显著不同依赖/安全/平台边界、独立版本与制品、可重复独立验收）。若两个仓库几乎每个 PR 都必须一起改动且接口未稳定，应先收敛合同或合并，不能无限拆分。

**当前状态**（以 内部根 catalog `components.toml` 与 内部迁移台账 `docs/MIGRATION.md` 为准）：根有 `cli` 与 `std`、`ext`、`tool`、`app` 四个 active 领域。Std 有六个已交付源码的 active 组件（collections/data/fs/io/system/text）与三个 planned（core/encoding/net）；Ext 有 18 个 planned 扩展叶（http/regex/archive 已有源码的显式 Package）与 active 的 Web Design/Preview；Tool 的 view/knowledge/prove/lint/conformance 为 active；应用领域的实际状态以该领域 catalog 为准。

## 公共源码投影

公共仓库共六个：`marqdo`（生态入口与公共索引）、`marqdo-cli`、`marqdo-std`、`marqdo-ext`、`marqdo-tool`、`marqdo-app`。**不为每个内部功能叶单独建立公共镜像仓。**

- 唯一实现：根仓库 `scripts/project-source.py` + 策略 `scripts/public-projection.toml`。它只从冻结 Git 对象读取，展开领域 gitlink 为普通目录，拒绝路径穿越、大小写/NFC 冲突、危险符号链接、超限文件、LFS 指针与凭证；转换仅限批准的内部 URL → 公共路径重写与受治理工作流生成，并记录转换摘要。
- 每个公共仓包含 `SOURCE_MAP.json`：内部组件仓库、源 SHA、路径、源 tree 摘要、投影 tree 摘要与转换摘要。**公开 commit SHA 不写入该提交自己的 `SOURCE_MAP.json`**，由外部投影状态与发行证据绑定，避免循环哈希。
- GitHub 与 Gitee 推送同一个公开 commit 对象（相同 SHA/tree）；Gitee 不构建、不重新打包、不单独递增版本。
- 根公共仓不要求递归克隆全部领域；`PUBLIC_SOURCE_MAP.json` 给出各公共仓与内部来源映射、当前公共 ref。普通用户从公共仓或 Release 获取源码与制品，不依赖内部 Gitea。
- 旧 `marqdo-ext-web` 聚合仓归档只读；Web 合同迁移为 `marqdo-ext` 的 `domains/web/` 逻辑子域，不再有活动 gitlink 或第二个权威合同。

## 语言与产品层（不因仓库变多而改变）

| 层 | 权威所有者 | 允许 | 禁止 |
| --- | --- | --- | --- |
| L0 语言核心 | CLI | Markdown 映射、AST、IR、Value、Memory、求值 | Web/AI/数据库专属关键字 |
| L1 平台能力 | CLI Capability Host | 权限、预算、通用资源/扩展机制 | 网页布局和业务协议 |
| L2 标准库 | Stdlib 各功能仓库 | 基础发行默认安装的通用低层算法及薄封装 | 依赖领域扩展或大型专业运行环境 |
| L3 扩展 | 各领域功能仓库 | 可选专业算法、协议和资源后端 | 修改或复制语言内核 |
| L4 应用 | 用户项目 | 使用已发布能力实现具体任务 | 作为默认基础发行依赖 |
| Tool（旁路） | 独立工具 | 通过公开 CLI 协议处理源码、分析及制品 | 伪装成 Runtime 插件，反向侵入核心 |

## 权威记录与递归校验

每个拥有子模块的聚合仓库只登记直接子组件；普通功能仓库不需要另建治理清单。配置与身份的唯一来源：

| 记录 | 权威内容 |
| --- | --- |
| `components.toml`（每层） | 组件 ID、父级路径、kind、state、owner、scope、`requires`、`checks_with`、release、active 入口 |
| `.gitmodules`（每层） | 直属子组件权威远端 |
| Git tree gitlink | 精确提交身份 |
| Cargo.lock / `marqdo.lock` / 现行 Bundle manifest | 相应依赖与制品身份 |
| 公共仓 `SOURCE_MAP.json` | 内部源身份 → 公共投影内容的可审计映射（派生视图，不是新的锁） |
| GitHub Actions run/job 与 Release 证据 | 唯一权威构建、测试与发布事实 |

主仓库 `scripts/check-layout.py` 校验 catalog、gitlink、远端与文件白名单。`--checkouts` 递归读取每个已挂载领域的固定提交，逐层验证 gitlink、远端、工作树和活跃入口，并检查全局 ID、依赖边界和无环性。CI 用 `--domain-paths` 在检出子组件前校验领域远端。[开发流程](DEVELOPMENT.md)

## 产品方向

Marqdo 用同一份可读源文稿连接业务意图、领域知识、可执行方法与证据。知识与方法须可寻址、可复用、可验证，并能追溯源版本与执行结果。人确认业务规则、验收基线与授权；智能体读取局部权威上下文、提出修改并使用批准能力；执行器验证输入、执行权限检查并记录结果。知识组织与检索由 Knowledge 负责，核验与呈现分别使用 Prove、View 和 Lint，MQDH 通过公开接口组合能力。开发实践见 [文稿与原生能力约定](DEVELOPMENT.md#文稿与原生能力的开发约定)。

## 各领域排他边界

| 领域 / 功能 | 应拥有 | 不应拥有 |
| --- | --- | --- |
| Stdlib/Core、Collections、Text、Encoding、Data、IO、FS、System、Net | 默认安装的通用低层能力及薄封装 | 专业计算、外部服务、HTTP 协议 |
| Ext-Net（HTTP/WebSocket） | URL、HTTP 客户端/服务端协议、SSE、Cookie、Multipart、WebSocket 帧与生命周期 | Web 页面模型、应用实时协作状态 |
| Web 逻辑子域 | 设计模型、快速预览、交付清单与组件复用 | 生产级前端框架、HTTP/DB/认证协议、AI 调度 |
| Browser | 将来可选的真实浏览器执行宿主与平台桥 | 本期 Web 原型必需依赖、第二套解释器 |
| AI / MCP | 模型访问、流式结果、工具调用数据；MCP 发现/调用/传输 | 全量 Agent 调度、HTTP 实现、Agent 框架 |
| Database / Storage / Cache / Auth | 参数化查询与事务、存储接口、TTL 缓存、OIDC/会话/RBAC | Web 后台页面、文件系统原语、替代 Capability Host |
| Crypto / Datetime / Regex / Archive | 成熟密码学封装、IANA 时区、完整正则、安全归档 | 自制不安全加密、重复宿主基础原语 |
| Document / Engineering | 文档显式编辑、工程操作与产物 | 静态分析或编辑器全栈平台 |
| Quantum / Linalg / Math | 量子态/电路/模拟、矩阵/张量/分解、数值与符号数学 | 复制矩阵内核、通用前端框架 |

上表是规划边界，不是开发完成承诺。旧标准库中 `net/http.mq.md`、`regex.mq.md`、`compress.mq.md` 的迁移必须有真实替代实现与验收才能退出原归属，不得先删造成回归，也不得长期维护两个官方实现。

## Web 领域

Web 的产品定义是**文档原生、可交互的前端设计原型及工程交付**，不是新的通用前端框架。GFM 表描述组件关系，普通 Markdown 描述内容与意图，链接表达精确的组件引用与设计依赖，有限场景表达交互原型；生产级前端由成熟框架完成。HTTP、数据库、认证、浏览器运行时仍是独立通用能力，不是原型工具的强制依赖。

- **唯一作者合同**：`marqdo-ext` 公共仓 `domains/web/docs/WEB-DESIGN.md`（内部为 `marqdo-ext` 仓同名路径）。主仓库、组件仓库和作者文档都引用它，不并列维护第二份现行合同；合同变更在该领域走 ADR 并与 Design/Preview 同候选验证。
- **领域验收**：作为 `marqdo-ext` 的逻辑检查组（`domains/web/scripts/domain-acceptance.sh`），不是新增仓库嵌套层级。
- **Web Design** `marqdo-ext-web-design`：独立 Rust library，唯一解释作者合同、消费真实 CLI Analysis、产出设计模型/诊断/handoff；不启动服务、不渲染 DOM、不复制 CLI parser。
- **Web Preview** `marqdo-ext-web-preview`：独立 executable + `tool.json`，注册唯一 `web` 命令；消费 Design 公开 API，生成离线安全预览与有限状态交互；不自行解释表格、不写任务专用 JS、不启动生产服务器。
- **组件模板** `web-components`：候选，只有至少两个独立真实复用模板及稳定合同后才准入，不阻塞首版。

## 生态构建依赖矩阵（marqdo#126）

| 消费者 | 允许的直接 Marqdo 生态依赖 | 禁止 |
| --- | --- | --- |
| CLI | 自身 crate 与同源 Worker | Std/Bundle、Tool、Ext、App、根发行批准 |
| Std | 已发布或固定的 CLI（运行测试） | Tool、Ext、App、根批准 |
| Tool | CLI | 把 Std/Ext/App 作为自身构建或发行前置 |
| Ext | CLI；可显式选装 Std | Tool、App、其它 Ext 的强制依赖；已登记的 Web Design/Preview 配对按其公开接口验证 |
| App | CLI/Std/Tool/Ext 的真实需要组合 | 环、反向依赖低层组件 |

构建、运行、协同验收、产品装配与治理归属是五种独立关系；只有真实构建依赖进入构建图，`checks_with` 只调度回归测试。依赖图由 `scripts/check-layout.py`、`scripts/impact.py` 与公共 CI 计划共同校验，发现环或越界边即失败。

## GitHub Actions 唯一权威

- 根公共仓维护可复用工作流（`candidate`、`component-ci`、`platform-build`、`integration`、`release`、`mirror`、`project-release`、`reconcile`）；CLI/领域/应用公共仓只放薄入口，调用根工作流的**精确完整 SHA**。
- 公开源码候选触发的构建只使用公开源码与公开依赖；runner 不持有 Gitea 凭证，不连接私有网络。内部状态回写由受控工具主动查询 GitHub 公共结果完成。
- 构建 job 无发行/签名权限；发布 job 在受保护 environment 中运行并通过批准；镜像 job 只读取已核验 GitHub Release 的原始字节写入 Gitee 指定仓库。
- 动作固定完整 commit SHA；不使用 `*-latest` runner 标签；PR/fork 不接触 secrets；不执行外部 PR 代码。真实 YAML 须经 actionlint/等价检查与试运行演练；在真实运行证据出现前一律标 `UNVERIFIED`。
- 测试通过与发行授权相互独立；测试 success 不会被自动升级为发版权限。组件版本 × 平台 × 制品角色只有一组不可变字节，镜像资产的 SHA-256 必须等于 GitHub 原始资产。

## 新增能力与公共边界

先复用职责匹配的组件。需要独立维护、依赖、安全或发行边界时，为新仓库发起评审；加入标准库须证明基础发行默认需要、至少三个领域真实复用、依赖闭包受控，并说明错误、授权和预算语义。新功能仓只需进入正确内部领域、登记稳定 ID/公开策略、真实依赖和验收入口；公共域投影自动展开，**禁止为普通功能叶默认新建 GitHub/Gitee 仓库、单独 CI 或版本索引**。

需要新增 builtin、HostOp、值类型、语法或公共协议字段时，在 CLI 提交 ADR，写明现有机制为何不足、最小复现、三个领域用例、替换及正负例。Web 专属需求不得进入 CLI 核心；设计领域能自己解释的内容留在 Web 合同。公开接口破坏性更新按同一候选组合切换产生者和消费者，保留单套现行协议；历史行为通过固定版本的历史发行复现。

## 架构门禁

| 门禁 | 检查与拒绝条件 | 权威 |
| --- | --- | --- |
| 归属唯一 | Git tree/catalog 递归一致，一个全局 ID 与远端只出现一次，不允许同功能两个官方实现 | 根 |
| 聚合纯度 | 根与领域聚合不含生产实现；新增文件须落在治理/集成/示例职责 | 根/领域 |
| 深度 | 超过两级 Gitlink 拒绝，除非批准 ADR 先更新单一规则 | 根 |
| 真实依赖 | active 不依赖 planned；requires DAG 无环；无父 checkout 或跨仓私有源码依赖 | 根/组件 |
| 公开投影 | 公共 tree 无私有 gitlink、无凭证/私有路径、同一输入确定同一 tree；SOURCE_MAP 与内容摘要可核验 | 根 |
| 平台诚实性 | 未在真实目标平台运行不得标 supported；构建成功不等于安装成功；UNVERIFIED 不得计 PASS | 组件/根 |
| 标准库准入 | 基础发行默认必需、低层、至少三类真实消费者、依赖与授权有界；新功能默认 extension | Stdlib/根 |
| 内核准入 | 新 builtin/HostOp/语法/协议字段须 ADR、最小复现、三个不相关领域用例；Web 专属需求不进入 CLI | CLI |
| Web 作者面 | 不新增核心语法、重复表头方言、隐式解析普通文档、HTML 注入默认通道 | Ext/Web |
| 通用渲染 | 新普通组件由设计文档复用实现；不得新增任务/页面/业务专用 renderer 分支 | Preview |
| 原型诚实性 | 模拟明确标注；无真实后端、无假执行、无伪造生产测试 | Web |
| 独立产品 | 组件能独立构建；只有实际产品需要才创建新仓库 | 各级 |
| 现行合同唯一 | 不引入旧协议 fallback、版本数组、旧语法探测；配对候选一次切换 | 各级 |
| 默认安装规模 | 基础制品不引入可选 Tool/领域环境；体积、构建时间及依赖增长记录基线 | 根/Stdlib |
| 范围控制 | 提交记录说明责任、改动和验收；无关重构拆独立任务 | 各级 |

每次架构变更须回答：谁是唯一责任方？是否必须新增公开边界？如何证明现有机制不足？能否在单仓修复？新功能能否独立测试？删除或替代了什么？回答不明确则不进入开发。

跨组件测试以真实 CLI/Worker、独立消费者和现行权限配置验证。Native 后端与外部工具按 CLI 安全边界执行，权限、隔离和预算声明以可验证的实际行为为准。
