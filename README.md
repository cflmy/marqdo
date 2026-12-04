# Marqdo

**Marqdo 是一门以 Markdown 为源文档的编程语言。** 用 `.mq.md` 可以把业务规则、公式、解释和可执行步骤写在同一份文档中。读者用 Markdown 阅读器查看正文，开发者用 Marqdo 检查、运行和验证其中的程序。

本仓库是 Marqdo 生态的**根治理仓库**：维护领域聚合、公共源码投影、GitHub Actions 唯一构建合同、双源发行索引与跨组件验收。内部实现与合并权威在自建 Gitea；公共源码与发行由 GitHub（国际）与 Gitee（国内镜像）承载，普通用户不需要内部服务器账号。

- 公共源码（GitHub）：<https://github.com/cflmy/marqdo> · Gitee：<https://gitee.com/cflmy/marqdo>
- 下载入口：<https://marqdo.com/download/>（Marqdo 基础发行与 MQDH 工作台）
- 架构边界：[docs/ARCHITECTURE.md](docs/ARCHITECTURE.md) · 开发流程：[docs/DEVELOPMENT.md](docs/DEVELOPMENT.md) · 公开发行政策：[docs/RELEASE-POLICY.md](docs/RELEASE-POLICY.md)

## 治理树（内部，最多两级 Gitlink）

```text
marqdo
├── cli/                 marqdo-cli（core，直接发布自身源码）
├── stdlib/              marqdo-std 领域聚合（domain，release=base）
├── extensions/          marqdo-ext 领域聚合（domain；domains/web/ 为 Web 合同逻辑子域）
├── tools/               marqdo-tool 领域聚合（domain）
└── apps/                marqdo-app 领域聚合（domain；harness 为 kind=app 产品叶）
```

根只登记 `cli` 与四个领域；每个功能组件只有一个父级、一个全局 ID 与一个权威远端。领域聚合只做治理、catalog、合同、示例与组合验收，不实现子组件业务。详见 [架构与所有权](docs/ARCHITECTURE.md) 与 [迁移台账](docs/MIGRATION.md)。

## 公共源码（GitHub + Gitee）

公共仓库共六个，由根唯一投影器生成，**不为每个内部功能叶单独建镜像仓**：

| 公共仓库 | 内容 |
| --- | --- |
| [marqdo](https://github.com/cflmy/marqdo) | 生态入口、治理文档、ADR、公共索引与 GitHub Actions 可复用合同 |
| [marqdo-cli](https://github.com/cflmy/marqdo-cli) | 语言规范、Rust 解释器、CLI、运行权限与公开协议 |
| [marqdo-std](https://github.com/cflmy/marqdo-std) | 九个标准库叶仓库的展开源码与独立发行 |
| [marqdo-ext](https://github.com/cflmy/marqdo-ext) | 扩展叶仓库 + Web Design/Preview + Web 作者合同 |
| [marqdo-tool](https://github.com/cflmy/marqdo-tool) | view / knowledge / prove / lint / conformance |
| [marqdo-app](https://github.com/cflmy/marqdo-app) | MQDH 应用源码与三平台发行工作流 |

每个公共仓携带 `SOURCE_MAP.json`，把内部组件提交映射到公共内容摘要；公共 tree 不含私有 Gitlink、凭证或内部部署配置。GitHub 与 Gitee 推送同一个公开 commit 对象，Gitee 只做原字节镜像，不独立构建或递增版本。

## 发行

- **GitHub Actions 是唯一权威 CI/CD 与官方制品生产平台**；Woodpecker 已退出生产与候选验收。
- GitHub 是公共 Release 原始渠道；Gitee 是同一制品/同一 tag 的国内镜像，下载 SHA-256 相同。
- 根仓是组合接受与推荐数据权威；`scripts/project-release.py` 生成唯一 `/data/current.json` 与不可变快照，官网与 MQDH 只读消费。
- 一次公开发行只承诺“产品 × 平台 × 版本 × 实际能力范围”，未验证平台明确标 blocked/未支持。范围、证据与延期项见 [公开发行政策](docs/RELEASE-POLICY.md) 与 [接受记录](docs/release-acceptance/)。

## 快速开始（用户）

从 [GitHub Releases](https://github.com/cflmy/marqdo-cli/releases) 或 [Gitee 镜像](https://gitee.com/cflmy/marqdo-cli/releases) 下载适合平台的发行包，保持 CLI、Worker 与旁置 `stdlib/` 的目录结构。将下面的内容保存为 `hello.mq.md`：

````markdown
# 问候示例

这一节说明程序的用途。下方函数由 CLI 执行。

## @exec main

`params()`

`打印("你好，Marqdo")`
````

```sh
marqdo check hello.mq.md
marqdo run hello.mq.md
```

## 参与开发（内部维护者）

```sh
git clone https://github.com/cflmy/marqdo/blob/main/.git
cd marqdo
git submodule update --init --recursive
python3 scripts/check-layout.py --checkouts
python3 scripts/check-repo-conventions.py
python3 -m unittest discover -s tests/integration
```

- 功能缺陷在功能仓库修复；领域合同/组合在领域聚合仓库；gitlink、公共投影、跨领域集成与发行组合在根仓库。
- 逐层晋升：组件 C2 → 领域 B2 → 根 A2；先推子仓提交，再更新父级 gitlink，父级 PR 不夹带子仓源码。
- 公共源码只能经 `scripts/project-source.py` 生成；不要在公共仓手工编辑。候选与发行证据只来自 GitHub Actions 真实运行。

[各仓库任务](docs/REPOSITORY-TASKS.md) · [仓库规范](docs/REPOSITORY-CONVENTIONS.md) · [架构决策记录](docs/adr/README.md) · [本地凭据](docs/DEVELOPMENT-CREDENTIALS.md) · [AGENTS](AGENTS.md)

旧版实现与文档可在历史标签查阅（例如 `v2.9.1`）。被取代的文档按时间线标注 `superseded` 并指向唯一权威。
