# 责任仓库与工单入口

从根 catalog（内部 `components.toml`）和各领域的 catalog 找组件、直接依赖与验收入口，用 Git tree 和各层 `.gitmodules` 确认固定提交与权威远端。先查[知识索引](KNOWLEDGE-INDEX.md)定位相关合同与源码路径，再进入具体仓库。职责边界见 [架构](ARCHITECTURE.md)，历史改名见内部迁移台账 `docs/MIGRATION.md`。

| 责任仓库 | 接收的工单 |
| --- | --- |
| `marqdo` | 生态治理、公共源码投影、共享 Actions 合同、跨领域集成、根组合接受与公开索引 |
| `marqdo-cli` | 语言语义、CLI/Worker、受控宿主和公共协议 |
| `marqdo-std` | 标准库聚合、Bundle 装配与组合验收；模块行为由 `marqdo-std-*` 叶仓负责 |
| `marqdo-ext` | 扩展组合及 `domains/web/` 作者合同；扩展实现、Design 和 Preview 行为各归叶仓 |
| `marqdo-tool` | Tool 组合与协调；View、Knowledge、Prove、Lint、Conformance 行为各归 `marqdo-tool-*` 叶仓 |
| `marqdo-app` | 应用组合与发行协调；MQDH 产品、安装及更新体验归 `marqdo-app-harness` |
| `apps/site` | 官网内容、静态站点构建、EdgeOne 部署和公网验收；发行事实由根仓公开数据工作流提供 |
| `apps/dsh-cflmy-wiki` | DSH 的只读 Wiki 接入；Wiki 文档和端点合同归 Wiki 仓 |
| `apps/dsh-marqdo` | DSH 用户级 Marqdo 环境和工具接入；运行时合同归 CLI |
| `marqdo-vscode` | VS Code 界面和集成；CLI 接口缺陷回对应上游 |

在内部 Gitea 查看[根工单](https://github.com/cflmy/marqdo/issues)和责任仓工单。跨仓任务以相互链接的责任工单交接，选取与当前候选匹配的验收证据。新工单和历史收口方式见 [开发流程](DEVELOPMENT.md#智能体领取与交付工单)。

组件状态由 catalog 决定。未启动且无源码提交的计划留在内部迁移台账 `docs/MIGRATION.md`，达到准入条件再按 [仓库规范](REPOSITORY-CONVENTIONS.md) 登记。
