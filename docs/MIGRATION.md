# 迁移台账

> **现行台账（2026-12-04，marqdo#114）**：以下“marqdo#114 领域重组迁移”一节是当前
> 唯一现行台账。其后的历史章节（标准库源码归位、Web 领域接入、v2 历史索引等）是
> 过程记录；与本节冲突时以本节、`components.toml`、各领域 catalog 与 Git tree 为准。
> 被取代的记录保留用于历史追溯，不再并列维护第二套现行结论。

## marqdo#114 领域重组迁移（现行）

### 基线冻结

| 对象 | 冻结身份 |
| --- | --- |
| 根内部提交 | `914ebd7a`（迁移前本地基线；Gitea `origin/main` 为 `0b319b19`） |
| 迁移后根提交 | `d430373b154393271ea3ad5e4908d78e5f6bb3e3`（PR marqdo#115 合并） |
| CLI | `63562d8ff5b40334366761ff4d3644d0dd5b458d`（rc.7 之后的当前固定提交） |
| 旧直属子模块 | 35 个（1 core、1 test、4 tool、9 std、18 ext、1 web domain、1 app） |
| Gitea 仓库 | 44 个（含 site、vscode、feedback fixture 等独立产品） |

### 目标治理树与迁移表

| 旧路径/仓库 | 新父级 | 新路径/仓库 | 组件 ID | 状态 |
| --- | --- | --- | --- | --- |
| `cli/` / marqdo-cli | 根（直属） | `cli/` / marqdo-cli | cli | active |
| `stdlib/*` 9 个直属 gitlink | `stdlib/` / marqdo-std（新） | `stdlib/<name>/` / marqdo-std-<name> | std-* | 6 active + 3 planned |
| `extensions/*` 18 个直属 gitlink | `extensions/` / marqdo-ext（新） | `extensions/<name>/` / marqdo-ext-<name> | 各扩展 ID | 按原 catalog 状态 |
| marqdo-web-design | `extensions/` / marqdo-ext | `extensions/web-design/` / marqdo-ext-web-design | web-design | active |
| marqdo-web-preview | `extensions/` / marqdo-ext | `extensions/web-preview/` / marqdo-ext-web-preview | web-preview | active |
| marqdo-ext-web（旧 Web 聚合） | 归档只读 | 合同迁至 marqdo-ext `domains/web/` | （不再是 domain） | archived |
| marqdo-view | `tools/` / marqdo-tool（新） | `tools/view/` / marqdo-tool-view | view | active |
| marqdo-knowledge | marqdo-tool | `tools/knowledge/` / marqdo-tool-knowledge | knowledge | active |
| marqdo-prove | marqdo-tool | `tools/prove/` / marqdo-tool-prove | prove | active |
| marqdo-lint | marqdo-tool | `tools/lint/` / marqdo-tool-lint | lint | active |
| marqdo-extension-conformance | marqdo-tool | `tools/conformance/` / marqdo-tool-conformance | conformance | active（kind=test） |
| marqdo-app-harness | `apps/` / marqdo-app（新） | `apps/harness/` / marqdo-app-harness | app-harness | active（kind=app） |

- 重命名使用 Gitea 原仓改名（保留历史、Issue 与权限），没有复制后双仓开发。
- 未建仓/未实现的 `std-core/encoding/net`、`web-components`、`hub`、`studio` 继续留在
  本台账，不伪造空功能仓；领域 catalog 只登记真实 gitlink。
- 独立产品 `marqdo-site`、`marqdo-vscode` 与内部 fixture `mqdh-feedback-e2e` 不进入
  治理树；其归属按独立产品 ADR 处理（见 `docs/adr/0003-*`）。
- 路径在叶级保持不变（`stdlib/text`、`extensions/http`、`tools/view`、`apps/harness`），
  因此 Bundle 装配、组件 entry 与消费者脚本的物理路径不需重写。

### 公共源码投影与双源发行

| 公共仓 | 来源 | 同步 |
| --- | --- | --- |
| marqdo | 根治理文档、ADR、公共索引、可复用工作流、`scripts/public/*` | GitHub/Gitee 同一 commit |
| marqdo-cli | cli 源码（无 gitlink） | 同上 |
| marqdo-std | marqdo-std 聚合展开（9 个叶） | 同上 |
| marqdo-ext | marqdo-ext 聚合展开（18 扩展 + web-design/web-preview + domains/web） | 同上 |
| marqdo-tool | marqdo-tool 聚合展开（5 个叶） | 同上 |
| marqdo-app | marqdo-app 聚合展开（harness） | 同上 |

- 唯一投影器为 `scripts/project-source.py`，策略 `scripts/public-projection.toml`；
  每个公共仓携带 `SOURCE_MAP.json`（不含自身 public SHA）。旧 `marqdo-view`、
  `marqdo-lint`、`marqdo-app-harness` 等中间镜像仓在投影完成后删除，不作为活跃镜像。
- 公共 Tag 使用组件前缀（`text-vX.Y.Z`、`bundle-vX.Y.Z`、`mview`/`view-vX.Y.Z`、
  `mqdh-vX.Y.Z`）；领域仓不产生隐式领域版本。
- Gitea push mirror 设置已删除，Gitee 只接收 GitHub Release 的原字节镜像，不构建。
- 公共 ref 与本图执行的详细证据见 `docs/evidence/2026-12-04-issue-114-migration.md`。

### 状态与证据

| 项 | 状态 | 证据 |
| --- | --- | --- |
| 内部领域树与 catalog 切换 | 已合并（PASS） | `scripts/check-layout.py --checkouts`、`check-repo-conventions.py`、`tests/integration`；证据见 `docs/evidence/2026-12-04-issue-114-migration.md` |
| 公共投影器与策略 | 已实现并完成六个公共仓投影（PASS） | `scripts/project-source.py`、`scripts/public/verify-source-map.py` |
| GitHub Actions 工作流 | 已生成，静态校验通过，**真实运行 UNVERIFIED** | `ci/public/**`；需维护者在 GitHub 上试运行 |
| GitHub/Gitee 双源发行 | 脚本与工作流就绪，**真实发行 UNVERIFIED** | `scripts/public/mirror-gitee.py`、`mirror.yml` |
| 安全/凭证/签名恢复门禁 | 本迁移未替代 M0 安全审计 | 需维护者按 marqdo#114 §11 复核 |

公共投影结果（GitHub 与 Gitee 同一提交）：`marqdo a6fcc916`、`marqdo-cli 129059c6`、
`marqdo-std 9b2c9ed6`、`marqdo-ext df66a0ac`、`marqdo-tool 161ee280`、
`marqdo-app 7fc411b0`。冗余中间镜像仓 `marqdo-view`、`marqdo-lint`、
`marqdo-app-harness` 已删除；Gitea push mirror 已移除；本地远端已按新仓名梳理。

其余历史章节保留为迁移过程记录。


## 权威盘点

历史主分支最后提交为 `1c55baabd570e18b9da8f9057cef2f848e176690`，v2.9.1 的发布提交为 `ffe06d7afab7acaed87be5ff16edddc37da536a2`。自建 Git 已核验旧标签和主分支。旧实现、文档、示例、测试与工作流以历史提交为迁移资料。[历史主分支末尾](https://github.com/cflmy/marqdo/commit/1c55baabd570e18b9da8f9057cef2f848e176690)

| 已有仓库 | 审计时默认分支 | 发行或证据 |
| --- | --- | --- |
| [marqdo-cli](https://github.com/cflmy/marqdo-cli) | `master` | v3.0.0-rc.7（当前接受；rc.6/rc.5 历史） |
| [marqdo-extension-conformance](https://github.com/cflmy/marqdo-extension-conformance) | `main` | 有独立固定 fixture |
| [marqdo-knowledge](https://github.com/cflmy/marqdo-knowledge) | `master` | v0.1.0-beta.3 |
| [marqdo-lint](https://github.com/cflmy/marqdo-lint) | `main` | v0.2.0 |
| [marqdo-prove](https://github.com/cflmy/marqdo-prove) | `master` | v0.1.0-beta.1 |
| [marqdo-view](https://github.com/cflmy/marqdo-view) | `master` | v0.3.0 |
| [marqdo-ext-web](https://github.com/cflmy/marqdo-ext/tree/main/domains/web) | `main` | Web 领域聚合，planned；唯一设计合同在 `docs/WEB-DESIGN.md` |
| [marqdo-web-design](https://github.com/cflmy/marqdo-ext/tree/main/web-design) | `main` | Web Design 组件，planned；初始开发文档 |
| [marqdo-web-preview](https://github.com/cflmy/marqdo-ext/tree/main/web-preview) | `main` | Web Preview 组件，planned；初始开发文档 |

CLI gitlink 的时间线为 rc.5（`c44b0f9`）→ rc.6（`6377673`）→ 当前接受的
rc.7（`63562d8`，tag `v3.0.0-rc.7`）。rc.5 只作为早期冻结归档与迁移审计的输入；
当前生态组合以根接受记录 `docs/release-acceptance/marqdo-linux-x86_64-3.0.0-rc.7.json`
与根投影 `v3.0.0-beta.2` 为准。Conformance 使用 CLI 已固定的真实 fixture 提交。

## 标准库和扩展目录

主仓库的 [标准库目录](../stdlib/README.md) 和 [扩展目录](../extensions/README.md) 通过 Git 子模块固定独立仓库的开发提交。Web Design 和 Preview 从 Web 领域聚合仓递归获取。是否参加发行验收以 [组件目录](../components.toml) 与该组件所在层的 catalog 为准。

**标准库（planned，聚合仓库 marqdo-stdlib 尚未创建）** · [core](https://github.com/cflmy/marqdo-std/tree/main/core) · [collections](https://github.com/cflmy/marqdo-std/tree/main/collections) · [text](https://github.com/cflmy/marqdo-std/tree/main/text) · [encoding](https://github.com/cflmy/marqdo-std/tree/main/encoding) · [data](https://github.com/cflmy/marqdo-std/tree/main/data) · [io](https://github.com/cflmy/marqdo-std/tree/main/io) · [fs](https://github.com/cflmy/marqdo-std/tree/main/fs) · [system](https://github.com/cflmy/marqdo-std/tree/main/system) · [net](https://github.com/cflmy/marqdo-std/tree/main/net)

**扩展（planned，独立组件）** · [math](https://github.com/cflmy/marqdo-ext/tree/main/math) · [linalg](https://github.com/cflmy/marqdo-ext/tree/main/linalg) · [quantum](https://github.com/cflmy/marqdo-ext/tree/main/quantum) · [http](https://github.com/cflmy/marqdo-ext/tree/main/http) · [websocket](https://github.com/cflmy/marqdo-ext/tree/main/websocket) · [ai](https://github.com/cflmy/marqdo-ext/tree/main/ai) · [mcp](https://github.com/cflmy/marqdo-ext/tree/main/mcp) · [crypto](https://github.com/cflmy/marqdo-ext/tree/main/crypto) · [database](https://github.com/cflmy/marqdo-ext/tree/main/database) · [storage](https://github.com/cflmy/marqdo-ext/tree/main/storage) · [cache](https://github.com/cflmy/marqdo-ext/tree/main/cache) · [security](https://github.com/cflmy/marqdo-ext/tree/main/security) · [browser](https://github.com/cflmy/marqdo-ext/tree/main/browser) · [document](https://github.com/cflmy/marqdo-ext/tree/main/document) · [archive](https://github.com/cflmy/marqdo-ext/tree/main/archive) · [engineering](https://github.com/cflmy/marqdo-ext/tree/main/engineering) · [regex](https://github.com/cflmy/marqdo-ext/tree/main/regex) · [datetime](https://github.com/cflmy/marqdo-ext/tree/main/datetime)

**Web 领域（active domain，WEB-05 起）** · 聚合 [marqdo-ext-web](https://github.com/cflmy/marqdo-ext/tree/main/domains/web)（唯一合同 `docs/WEB-DESIGN.md`）· 子组件 [marqdo-web-design](https://github.com/cflmy/marqdo-ext/tree/main/web-design) · [marqdo-web-preview](https://github.com/cflmy/marqdo-ext/tree/main/web-preview)

## 分层治理与领域聚合（2026-11-26 起）

根 catalog 支持唯一的新增类型 `kind = "domain"`（聚合治理角色），治理树最多两级：**根 → 领域聚合 → 功能组件**。规则要点：

- 每个拥有子模块的聚合仓库只登记直接子组件；全局 ID 与权威远端唯一；功能仓库仍只有一个父级。Gitlink 是提交身份唯一权威，`.gitmodules` 是权威远端唯一记录。
- 聚合仓库可拥有 `components.toml`、`.gitmodules`、领域公共规范、跨组件集成测试、综合示例、发布装配脚本、ADR 与维护指南；**禁止**生产实现与源码复制。
- 已有 `planned` 仓的 gitlink 固定真实开发提交。尚无提交的组件只登记计划，激活以后再填写真实 `entry` 并计入完成率。领域及其后代分别登记在各自父仓库。
- 领域激活门禁：子组件具备真实入口与候选提交、领域 catalog 与 gitlink 一致、领域 CI 通过、根 `check-layout.py --checkouts` 递归校验通过、存在依赖关系的组件以同候选证据验证。
- 主仓库 `scripts/check-layout.py` 已引入 domain 角色与递归校验；统一 CLI 制品准备、声明驱动调度、递归影响分析仍在推进，CI 证据以真实候选为准。

当前状态：**有一个 active 领域**——Web（`extensions/web`，聚合仓 marqdo-ext-web，子组件 design/preview 已在其 catalog 激活并登记真实入口，web-components 仍 planned）；标准库聚合 marqdo-stdlib 尚未创建，九个 `std-*` 保持根 catalog 的 planned 直属记录；HTTP/WebSocket 等仍为独立 planned 扩展，等至少两个真实组件形成共同边界后再评估聚合。首批 Web 实施工单为 WEB-00（合同与真实 Analysis 风险探测）、WEB-01（Design）、WEB-02（Preview）、WEB-03（handoff/组件图）、WEB-04（组合案例与框架交付）、WEB-05（根接入与冷安装），WEB-06（components）为候选；工单在对应责任仓库创建。Web 合同语义冲突由 marqdo-ext-web 协调，不回流 CLI 核心。

## 阶段与阻塞

| 原分支 | 独立仓库与迁移状态 |
| --- | --- |
| `gh-pages` | 官网架构、v2.9.1 源内容和部署快照均已迁入 marqdo-site；生产入口已于 2026-12-02 切换到 `marqdo.com`（EdgeOne Pages），历史内容仅保留在 `legacy-source-v2.9.1`/`legacy-pages-v2.9.1` 标签。[托管切换工单](https://github.com/cflmy/marqdo-site/issues/1) 已关闭。 |
| `vscode-extension` | 扩展目录历史归档到 marqdo-vscode 的 `legacy-v2.8.0`。现行 CLI 适配和新版 VSIX 由扩展仓独立开发和验收。[首版实现工单](https://github.com/cflmy/marqdo-vscode/issues/1) |

| 阶段 | 当前范围 | 后续验收 |
| --- | --- | --- |
| M0 盘点 | 自建 Git、历史标签、已有六组件和新仓位 | 通过真实远端候选持续维护台账 |
| M1 集成骨架 | 六个 active gitlink，另固定 28 个直属和 2 个 Web 子级的 planned 开发提交 | 查看候选 Woodpecker 运行及各组件独立 CI |
| M2 标准库切换 | **已切换基础发行**：当前为 CLI/Worker + Bundle 0.3.0（rc.7 归档）；rc.5 是历史输入；HTTP/Regex/Archive 已验证 | [CLI 外部 Bundle](https://github.com/cflmy/marqdo-cli/issues) 与 [九组件切换](https://github.com/cflmy/marqdo/issues) 完成；strict/perf 门禁限制见当前接受记录 |
| M3 跨仓闭环 | 工单、人工候选、同 SHA 门禁 | [跨仓库 CI](https://github.com/cflmy/marqdo/issues) 跟踪真实缺陷闭环、候选通知鉴权、去重和影响分析 |
| M4 领域接入 | Web 领域 active：WEB-00..04 完成，领域 catalog/gitlink 固定 Design/Preview；根 catalog 激活与 gitlink 一次切换 | 根 `check-layout --checkouts`、领域组件入口、`web` Tool 冷安装与既有消费者同候选证据；Stdlib 聚合按 STD-01..04 独立推进 |
| 后续领域 | 空仓和预期职责 | 逐组件开展最小真实功能、独立 CI、制品与接入 |

### 标准库切换顺序

1. CLI 打包器与产品测试接受单一显式外部 Bundle 输入。内核独立编译；制品仍附带一个校验过的标准库。
2. 标准库在各组件维护唯一生产源码和自测。组装拒绝冲突、符号链接或测试污染，调用 CLI 权威打包器。std-io 维护 print/打印 的别名元数据。
3. HTTP、Regex、Archive 的真实替代和授权回归先行。候选同时移除 CLI 中旧领域宿主服务和旧导入。
4. 验证同输入两次组装结果、摘要及路径负例、C1/C2/C3、独立冷安装和真实工具集成后，再切换基础发行。**历史切换记录：2026-11-27 rc.5 归档（sha256 `fd7a313e...`）发布、CLI gitlink 固定 `c44b0f9`（见 `docs/evidence/2026-11-27-base-release-rc5-switch.md`，仅作历史证据）。当前基础发行以 rc.7 + Bundle 0.3.0 的根接受记录 `docs/release-acceptance/marqdo-linux-x86_64-3.0.0-rc.7.json` 与根投影 `v3.0.0-beta.2` 为准；strict L1 与获批节点 G4 仍为 UNVERIFIED 限制。**

## 标准库源码归位迁移（marqdo#9，2026-11-26 M0 冻结）

本节是标准库迁出的**唯一现行台账**，取代此前按未来目录规划起草的路径表（如 `system/clock.mq.md`、`io/index.mq.md`）；旧路径方案会改变公开 `std:` 路径，与“迁移不改语言/库语义”冲突，已作废。详细实施与验收见父仓工单 [marqdo#9](https://github.com/cflmy/marqdo/issues)，各接收仓子工单在对应仓库 issue #1。

### 基线与身份（M0）

| 对象 | 权威身份 |
| --- | --- |
| 根仓库 | `cflmy/marqdo@484cb10d66db9b92f0527499642ae6abddb3ef29` |
| CLI 标准库源 | `cflmy/marqdo-cli@452e9a32bd9e40dba427d4180691c58bab74449e`（RC.4 发行组合；`stdlib/` 自 `4bbefc9` 起未变） |
| 迁移前 Bundle | `marqdo-stdlib@0.1.0`，tree digest `sha256:5407d3665ba2fe105820d0f1af5efaafa10c277a69eb819c3225719813c8c713`（含 `tests/`） |
| 公开函数台账 | 20 个模块、151 个 H2 函数，由基线 Bundle 上 `marqdo inspect --signature` 生成并记入各接收仓工单 |
| CLI 显式 Bundle 输入 | [marqdo-cli#11](https://github.com/cflmy/marqdo-cli/issues) Phase A（PR #12）已提供 `--stdlib-dir`/pin 校验；Phase B（删除仓内源树）以本台账根组合验收为前置 |

### 模块归属与冻结发布路径

接收仓库负责源码、测试和后续缺陷；根只做组合、锁定和验收。`modules/` 镜像 Bundle 根相对路径，只收模块不收 `tests/`；官方 manifest 由根唯一生产者生成。

| 原 CLI 路径（相对 `stdlib/`） | 接收仓 / 工单 | 冻结发布路径（Bundle 根相对） | 公开函数 |
| --- | --- | --- | --- |
| `clock.mq.md` | [std-system#1](https://github.com/cflmy/marqdo-std/issues) | `clock.mq.md` | 1 |
| `datetime.mq.md` | [std-system#1](https://github.com/cflmy/marqdo-std/issues) | `datetime.mq.md` | 14 |
| `env.mq.md` | [std-system#1](https://github.com/cflmy/marqdo-std/issues) | `env.mq.md` | 2 |
| `process.mq.md` | [std-system#1](https://github.com/cflmy/marqdo-std/issues) | `process.mq.md` | 1 |
| `random.mq.md` | [std-system#1](https://github.com/cflmy/marqdo-std/issues) | `random.mq.md` | 2 |
| `format.mq.md` | [std-io#1](https://github.com/cflmy/marqdo-std/issues) | `format.mq.md` | 8 |
| `io.mq.md` | [std-io#1](https://github.com/cflmy/marqdo-std/issues) | `io.mq.md` | 5 |
| `io/console.mq.md` | [std-io#1](https://github.com/cflmy/marqdo-std/issues) | `io/console.mq.md` | 4 |
| `io/stream.mq.md` | [std-io#1](https://github.com/cflmy/marqdo-std/issues) | `io/stream.mq.md` | 3 |
| `data/json.mq.md` | [std-data#1](https://github.com/cflmy/marqdo-std/issues) | `data/json.mq.md` | 22 |
| `data/csv.mq.md` | [std-data#1](https://github.com/cflmy/marqdo-std/issues) | `data/csv.mq.md` | 7 |
| `data/table.mq.md` | [std-collections#1](https://github.com/cflmy/marqdo-std/issues) / [std-data#1](https://github.com/cflmy/marqdo-std/issues) | `collections/table.mq.md`（8 个值操作）/ `data/table.mq.md`（4 个序列化） | 12 |
| `fs/file.mq.md` | [std-fs#1](https://github.com/cflmy/marqdo-std/issues) | `fs/file.mq.md` | 14 |
| `path.mq.md` | [std-fs#1](https://github.com/cflmy/marqdo-std/issues) | `path.mq.md` | 8 |
| `text.mq.md` | [std-text#1](https://github.com/cflmy/marqdo-std/issues) | `text.mq.md`（`utf8编码` 薄封装） | 1 |
| `text/utf8.mq.md` | [std-text#1](https://github.com/cflmy/marqdo-std/issues) | `text/utf8.mq.md`（唯一编解码实现） | 10 |
| `net/http.mq.md` | [ext-http#1](https://github.com/cflmy/marqdo-ext/issues) | 显式 Package 入口 `index.mq.md`，**不进入默认 Bundle**，不再是 `std:` | 11 |
| `regex.mq.md` | [ext-regex#1](https://github.com/cflmy/marqdo-ext/issues) | 显式 Package 入口 `index.mq.md`，**不进入默认 Bundle**，不再是 `std:` | 22 |
| `compress.mq.md` | [ext-archive#1](https://github.com/cflmy/marqdo-ext/issues) | 显式 Package 入口 `index.mq.md`，**不进入默认 Bundle**，不再是 `std:` | 2 |
| `demo.mq.md` | 不设接收仓；根 Bundle 组合 fixture | 不作为公开安装模块 | 2 |

`std-core`、`std-encoding`、`std-net` 没有与之对应的旧模块：本轮不发空工单、不激活、不要求补齐未来规划；若已实现模块被本期 Bundle 实际依赖，再按真实依赖补充工单。

### 原测试断言归属

每项必须在新归属留下真实执行证据；跨模块断言归根 Bundle 组合测试。

| 原 `stdlib/tests/` 文件 | 接收仓 | 断言载体 |
| --- | --- | --- |
| `clock.mq.md`、`datetime.mq.md`、`env.mq.md`、`process.mq.md`、`random.mq.md` | std-system | 组件 case，覆盖原 Rust 断言 |
| `console.mq.md`、`format.mq.md`、`io.mq.md`、`stream.mq.md` | std-io | 组件 case + resource 端点事件检查 |
| `csv.mq.md`、`json.mq.md` | std-data | 组件 case，覆盖原 Rust 断言 |
| `table.mq.md` | std-collections（值操作）+ std-data（GFM）+ 根组合 | 切分后的组件 case 与根组合用例 |
| `fs.mq.md`、`path.mq.md` | std-fs | 组件 case，覆盖原 Rust 断言 |
| `text.mq.md`、`utf8.mq.md` | std-text | 组件 case，覆盖原 Rust 断言 |
| `http.mq.md` | ext-http | 领域回归（基线仅运行级覆盖，需补真实断言） |
| `regex.mq.md` | ext-regex | 领域回归，覆盖原 Rust 断言 |
| `compress.mq.md` | ext-archive | 领域回归，覆盖原 Rust 断言 |
| `demo.mq.md` | 根 Bundle 组合测试 | 组合运行证据 |

### 决策与取舍

1. **冻结路径**：以 Bundle 根相对路径为公开身份，迁移不改 `std:` 导入路径；被旧台账规划改名（如 `system/clock.mq.md`、`io/index.mq.md`）的条目按本表冻结。
2. **测试不随发行**：`tests/` 迁入组件仓并留在仓库外，默认 Bundle 只含模块；因此 Bundle 内容必然变化，版本与 digest 由 MIG-BUNDLE 唯一生产者显式更新，摘要算法不变。
3. **Table 切分**：值操作以 `std:collections/table` 为唯一权威，GFM 序列化以 `std:data/table` 为唯一权威；不保留旧 `std:data/table` 的值操作兼容转发，已知消费者在同一候选内更新。
4. **Text 去重**：UTF-8 编解码唯一实现在 `text/utf8.mq.md`，`text.mq.md#utf8编码` 为保留公开名称的薄封装。
5. **IO 别名**：`io.mq.md` 保持官方 `print`/`打印` 的别名目标 `写值`，签名与 effects 不变；别名元数据仍由 Bundle 生产者生成。
6. **三个领域模块**：HTTP/Regex/Archive 迁入既有扩展仓，按现行 Package 布局以 `index.mq.md` 为唯一公开入口（消费者经 `@alias` 显式依赖），退出默认 Bundle，不保留隐藏的 `std:` fallback；HTTP 的 bundle 内相对 import 改为公开 `std:text/utf8`。CLI 现有 `regex.*`/`compress.*` 宿主请求是历史例外，本轮不删除也不新增同类请求，彻底消除另开工单。
7. **`demo.mq.md`**：不作为公开库模块，转为根 Bundle 组合 fixture，避免为了放置文件创建无独立责任的新仓库。
8. **staging 不是发行**：迁移期为了隔离测试，允许用基线 Bundle 覆盖组件模块并重算 digest 的 staging 组合；它不是官方发布源，最终只有根唯一生产路径。
9. **CLI 侧最小修改**：Phase A 显式制品输入已落地；Phase B 删除仓内官方源树只在组件替代与根组合验收通过后执行，不同时进行核心重构。
10. **未创建的新仓**：不为缺失模块创建同名替代仓；`marqdo-stdlib` 聚合仓仍未建立，聚合治理按原独立计划推进，不阻塞本次源码归位。

### 迁移状态

| 项 | 状态 | 证据 |
| --- | --- | --- |
| M0 盘点与派单 | 完成 | 本节、9 个接收仓 issue #1、[marqdo#9](https://github.com/cflmy/marqdo/issues) 评论 |
| 组件接收（源码+断言） | 候选已推送（6 个 std 仓，同候选配对） | [std-text PR #2](https://github.com/cflmy/marqdo-std/issues)、[std-system PR #2](https://github.com/cflmy/marqdo-std/issues)、[std-io PR #2](https://github.com/cflmy/marqdo-std/issues)、[std-fs PR #2](https://github.com/cflmy/marqdo-std/issues)、[std-data PR #2](https://github.com/cflmy/marqdo-std/issues)、[std-collections PR #2](https://github.com/cflmy/marqdo-std/issues) |
| 领域模块（http/regex/archive） | 候选已合并为显式 Package | [ext-http PR #2](https://github.com/cflmy/marqdo-ext/issues)、[ext-regex PR #2](https://github.com/cflmy/marqdo-ext/issues)、[ext-archive PR #2](https://github.com/cflmy/marqdo-ext/issues) |
| Bundle 唯一生产者 | 已实现，M2 候选真实构建两次逐字节一致 | `scripts/build-stdlib.py`、`scripts/stdlib-bundle.json`、`tests/integration/test_build_stdlib.py` |
| 组合验收入口 | M2 候选 PASS（组件 entry + 跨仓组合 + 负例 + 相邻离线安装 + CLI 确定性打包） | `scripts/acceptance-stdlib.py`、[M2 候选证据](evidence/2026-11-26-stdlib-m2-candidate.md)、[根 PR #11](https://github.com/cflmy/marqdo/issues) |
| CLI 旧源树删除 | 候选完成：CLI 仓已无 `stdlib/` 源树、无编译期 fallback，pin 指向生态 Bundle | [marqdo-cli#11](https://github.com/cflmy/marqdo-cli/issues)、[CLI PR #17](https://github.com/cflmy/marqdo-cli/issues)、[Phase B 证据](https://github.com/cflmy/marqdo-cli/blob/migration/cli-stdlib-phase-b/docs/evidence/2026-11-27-issue-11-phase-b.md) |
| 统一 CLI/Worker/Bundle 制品输入（ECO-02 核心） | 已落地：integration.sh 由同一根候选派生全部输入，不再使用 View 冻结制品 | 根 `scripts/integration.sh`、[marqdo#7](https://github.com/cflmy/marqdo/issues) |
| 根组合与切换 | **已晋升**：`main` = `f4e292e`，固定 CLI Phase B `deadf6e` 与六个 std/三个 ext 组件；根生态 CI（pipeline 38）PASS | [M3 证据](evidence/2026-11-27-stdlib-m3-candidate.md)、[根 PR #12](https://github.com/cflmy/marqdo/issues) |
| M4 发行级验收 | 离线冷安装 PASS（`ubuntu:24.04 --network none`，归档 `sha256:377d2787...`）；多平台不在本线支持矩阵 | [M3 证据的晋升章节](evidence/2026-11-27-stdlib-m3-candidate.md#晋升与-m4-验收) |

## v2 功能历史索引

按表中的归属逐项拆分工单，记录来源路径、目标接口、正负例、状态和真实测试提交。

| 旧版 lib 模块 | 目标 | 迁移决策 / 主要缺口 |
|---|---|---|
| archive | archive | ZIP/TAR 等安全归档；现有 gzip 迁移，测试路径穿越 |
| browser | browser | 31 个 H2 所涉 DOM、存储、事件、fetch、WS、下载；不复制旧 WASM runtime |
| bytes | std-text / std-encoding | 字节值、slice、UTF-8 归 Text，base64 归 Encoding，单一 byte 表示 |
| cli | std-system | 应用参数 parse，非 CLI 自身 flag parser |
| csv | std-data | 已有 parse/format；补非法输入与多行测试 |
| datetime | std-system / datetime | UTC 基础已有；时区、DST 和高级日历明确拆分 |
| document | document | sections、tables、links、code blocks、replace；通过受支持静态事实与显式文件编辑 |
| encoding | std-encoding | Base64/Base32/Hex 编解码缺失 |
| foreign | CLI 现有 Foreign / 独立可选会话扩展（待 ADR） | one-shot run/call 已有；不恢复 set_cmd/register 等隐式动态机制；session/replay 需真实设计 |
| fs | std-fs / document / engineering | 40 个 H2 涵盖文件操作；新版14个 H2；二进制、递归、原子、临时、读写组合；文本 patch/工程 sync 归相应扩展 |
| hash | crypto | SHA/HMAC 等，密码学不进入内核 |
| html | web（合同见 WEB-DESIGN） | HTML escape/unescape 属渲染安全细节，按 WEB-DESIGN 与 Preview 安全合同处理；不恢复旧页面/模板插件模型 |
| json | std-data | parse/stringify 已有；get/keys/set 等可复用 collections；严格 Result |
| log | std-system | 结构化、level、输出门面，不引入服务框架 |
| math | std-core / math | abs/min/max/clamp 基础归 Core；数值、超越、公式、CAS、绘图归 Math；随机归 System |
| net | std-net / http / ai / document | TCP/TLS 基础归 Net；HTTP/SSE/cookie/multipart/download 归 HTTP；OpenAI 特定 SSE 归 AI；Markdown 解析归 Document 或公开静态事实 |
| path | std-fs | join/normalize 等已有；relative/with_extension 等补齐 |
| plugin | CLI 现行扩展选择机制 | 不迁移 load/unload 自动加载；使用显式 descriptors、lock、grant |
| re | regex | 查找/替换/分割/捕获和现有纯子集、成熟后端，取消宿主 convenience 重复 |
| result | std-core | ok/error/value_or，统一现行可恢复错误约定 |
| secrets | std-system / crypto | token 生成归 System，密钥/密码学安全操作归 Crypto；不泄漏 secret |
| stats | math | mean/median/stdev；定义样本与总体、空集合、精度 |
| subtask | CLI Structured Tasks（待开发） / std-system | spawn/join/cancel 等先验证通用语义；库只薄封装，不移植旧 scheduler |
| sys | std-system / CLI 公共事实 | env/args/process/clock；旧 stream_publish 和 meta 由现行 Observation/Analysis 或真正应用输出处理；不恢复隐式环境写入 |
| table | std-collections / std-data | 60 个 H2 入口（List/Map/Table 混合）；值操作归 Collections，GFM/数据格式归 Data |
| text | std-text | trim/split/join、contains/replace、大小写、repeat/pad 等缺口 |
| time | std-system | now/UTC parse 已部分有；sleep 仅在受控原语可用后实现 |
| toml | std-data | parse/stringify/try_parse，实际支持标准及错误边界 |
| url | http | URL parse/query/percent 与同协议归属，std-net 不重复 |
| uuid | std-system | v4 使用 OS entropy；检查版本/variant |
| writeback | document / engineering | 显式有界编辑、来源摘要及冲突检查；不恢复隐式自修改/自动 oracle writeback |
| lint/narrative | lint Tool | 静态诊断与显式修复，不进 CLI runtime |

### 领域与插件

| 旧目录 | 目标及处理 |
|---|---|
| `ext/ai` + `plugins/llm` / `plugins/agent` | AI 模型协议、MCP 独立迁移；agent 97 个 H2 涉及 workflow/memory/工具/恢复等，按真实通用能力拆分，不整体复制。qdagent 应用管理其自己的最小工作流、记忆、意图和 SKILL，不作为通用标准库。知识检索、证明分别由对应 Tool；sandbox 用 CLI 的实际保证，不伪造 OS 隔离。 |
| `ext/linalg` + `plugins/linalg` | Linalg；迁移数值算法、复数及矩阵符号知识；重新适配 ABI，减少重复。 |
| `ext/quantum` + `plugins/quantum` | Quantum；gate/state/circuit/simulate/density/viz，移除与 Linalg 重复的实现或建立经测试的后端共享边界。 |
| `ext/net` | HTTP、WebSocket、URL，低层 TCP/TLS 归 Std Net。 |
| `ext/data` | Database/Cache/Storage；form/admin/api/view 的 Web 部分归 Web，数据验证及查询归唯一相应库。旧 Web Go plugin 的 DB、storage、cache 子模块分别迁移。 |
| `ext/security` | Security + Crypto；旧 Go plugin auth/OIDC/RBAC/tenant/password 按归属拆分，不混入 Host capability。 |
| `ext/web` + `plugins/web` | 拆为 Web 设计原型领域（唯一合同见 marqdo-ext-web `docs/WEB-DESIGN.md`：设计文档解释、递归组件、有限场景、离线预览与 handoff）与 HTTP/WebSocket/Browser/Database/Security 各自独立组件；删除 monolithic Go plugin 调度与旧页面模型，不恢复旧 Web Artifact 兼容层。 |
| `ext/engineering` + `plugins/engineering` | Engineering；Git 操作、文件、archive 分配给已有权威库，避免重复平台操作。 |
| `crates/marqdo-wasm`、旧 browser examples | Browser 组件参考；语言核心可移植性需要 CLI 工单，而非复制旧执行器。 |
| 旧 `src/knowledge`/proof/view/lint/对应历史 CI 与 examples | 独立 Tool，只迁移所需知识、算法和 fixture；当前公共 Analysis/Observation 优先；新旧协议不并存。 |
