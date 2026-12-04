# Marqdo 维护指引

1. 先读 [智能体领取与交付工单](docs/DEVELOPMENT.md#智能体领取与交付工单)，用 [责任仓库](docs/REPOSITORY-TASKS.md)、[架构](docs/ARCHITECTURE.md) 与 catalog 确定唯一所有者。
2. 保留工作区已有改动。在责任仓围绕工单的最小复现、权威合同和验收修改；涉及公共语言语义在 CLI 走 ADR，Web 作者语义只在 [marqdo-ext 的作者合同](https://github.com/cflmy/marqdo-ext/blob/main/domains/web/docs/WEB-DESIGN.md) 走 ADR，Design/Preview 同候选验证。
3. 组件独立 CI 与 C2→B2→A2 组合晋升分别记录。先推子仓，再更新精确 gitlink。GitHub Actions 是唯一权威 CI；用公共投影身份和实际 run/job 回写内部候选状态。
4. Web 原型遵循现有语言与作者合同：解释有限、确定、离线。生产业务与真实网络、数据库、认证归目标应用；禁止新增 Web 核心语法、复制解析器、注入 HTML 或业务 JS。
5. 发行合同及独立发行、根接受、镜像、官网投影边界见 [发行政策](docs/RELEASE-POLICY.md)。候选命令、FAIL/UNVERIFIED、进度与取代关系写在相应 Issue/PR。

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
