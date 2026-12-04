# ADR 0003：公共源码投影、GitHub Actions 唯一构建与 GitHub/Gitee 双源发行

- 状态：已采纳（2026-12-04，维护者在 [marqdo#114](https://github.com/cflmy/marqdo/issues) 的 P0 指令）。
- 范围：根仓库、CLI、Std/Ext/Tool/App 四个领域聚合、公共 `marqdo`/`marqdo-cli`/`marqdo-std`/`marqdo-ext`/`marqdo-tool`/`marqdo-app` 仓库、MQDH 与官网发行链路。
- 现行权威：`docs/ARCHITECTURE.md`、`docs/DEVELOPMENT.md`、`docs/RELEASE-POLICY.md`、`components.toml` 与各领域 catalog。本 ADR 记录决策与理由，不构成第二套规范。

## 决策

1. **内部多仓，外部领域聚合**。内部治理树保持最多两级 Gitlink：根 → 四个领域聚合（`marqdo-std`、`marqdo-ext`、`marqdo-tool`、`marqdo-app`）→ 功能组件；`cli` 保持根直属。Tool 与 App 从根 leaf 改为领域聚合；Web 旧聚合仓降为 `marqdo-ext` 的 `domains/web/` 逻辑子域并归档只读。
2. **公共源码投影唯一实现**。`scripts/project-source.py` + `scripts/public-projection.toml` 是唯一投影器：从冻结 Git 对象展开领域 gitlink 为普通目录，执行安全规范化与已记录转换，生成 `SOURCE_MAP.json`，在 GitHub 与 Gitee 推送同一个公开 commit 对象。禁止为功能叶单独建公共镜像仓，禁止手工编辑公共仓。
3. **GitHub Actions 是唯一权威 CI/CD**。根公共仓维护 `workflow_call` 可复用工作流；CLI/领域/App 公共仓只有调用精确根公共 commit SHA 的薄入口。每个第三方 action 固定完整 commit SHA；公开 runner 不持有 Gitea 凭证；PR/fork 不接触 secrets。Woodpecker 从生产、候选验收、发布与对账中退出。
4. **GitHub 原始发行，Gitee 同字节镜像**。`release.yml` 在受保护 environment 中核验冻结资产、创建 GitHub Release 并匿名回读；`mirror.yml` 只获取已核验 GitHub 资产的原始字节，创建同 tag Gitee Release 并回读。Gitee 不构建、不签名、不重新压缩、不单独递增版本、不覆盖冲突资产。双平台不具跨站原子性：失败保留 GitHub 有效发行，Gitee 记 pending/failed，仅重试缺失字节。
5. **发行粒度与 tag 前缀**。每个功能组件保持独立 SemVer；领域公共仓不产生隐式领域版本；tag 使用组件 ID 前缀（`<component>-v<semver>`、`bundle-v<semver>`、`mqdh-v<semver>`）。事实分离：组件 CI、组件发布、消费者接入、根接受、镜像完成互不推导。
6. **单一公共索引**。根 `scripts/project-release.py` 继续作为唯一 `/data/current.json` + 快照生产者；官网/MQDH 只读消费，不建立第二套版本表或网络协议 fallback。

## 理由

- 修复自建 Gitea 匿名访问关闭后公共交付被单点影响的问题，同时不要求把几十个功能仓逐个镜像到两个平台。
- 保持内部多仓的独立实现/测试/发行价值，但把公共源码、构建与分发的维护成本收敛到六个公共仓与一套 Actions 合同。
- GitHub Actions 单一平台避免工具链、证据、产物、权限与失败恢复在 Woodpecker/GitHub/Gitee Go 之间分裂。
- Gitee 只做原字节镜像满足国内匿名下载需求，同时避免第二个构建权威与字节不一致。

## 影响与迁移

- 内部仓库：新建 `marqdo-std`/`marqdo-ext`/`marqdo-tool`/`marqdo-app`；改名 `marqdo-view→marqdo-tool-view`、`marqdo-knowledge→marqdo-tool-knowledge`、`marqdo-prove→marqdo-tool-prove`、`marqdo-lint→marqdo-tool-lint`、`marqdo-extension-conformance→marqdo-tool-conformance`、`marqdo-web-design→marqdo-ext-web-design`、`marqdo-web-preview→marqdo-ext-web-preview`；归档 `marqdo-ext-web`。迁移表与逐项状态见 [迁移台账](../MIGRATION.md)。
- 公共仓库：保留 `marqdo`/`marqdo-cli`；新建 `marqdo-std`/`marqdo-ext`/`marqdo-tool`/`marqdo-app`；删除冗余中间镜像仓 `marqdo-view`、`marqdo-lint`、`marqdo-app-harness`。Gitea 仓库 push mirror 设置删除，避免覆盖公共投影。
- 消费者：官网、MQDH 与 CLI 的下载/更新发现迁移到同一公共索引；历史发行通过不可变记录复现，不保留双协议探测。

## 未决与未验证（不视为完成）

- 真实 GitHub Actions 运行、三平台安装、签名/公证与首次双源发行：**UNVERIFIED**，需维护者在 GitHub 上执行并留证。
- Gitee 账户配额、大附件（MQDH 安装器）上传与匿名下载实测：**UNVERIFIED**。
- M0 安全恢复（凭证轮换、受攻击期审计、签名密钥复核）：本 ADR 不替代 marqdo#114 §11 的安全门禁。
- 历史 Gitea Release 的迁移/登记：按 marqdo#114 §14.6 逐项确认，未确认资产不冒充新官方发行。
