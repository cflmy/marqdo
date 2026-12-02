# Windows 复核与公共 Beta 发版判定（2026-12-02）

Date: 2026-12-02.
根提交: `857914a88d720fcb4a2bad8cee7ddec99e2ed420`（main），本记录所在提交包含
主仓库的平台兼容修复；本记录不改变组件 gitlink。
平台: Windows 11 家庭版 10.0.22631，Intel i7-1360P，x86_64。

## 1. 本轮改动范围（仅主仓库）

目的：让主仓库的治理检查与本机可执行的验收入口在 Windows 开发机上真实通过，
消除此前“平台问题导致验证一直不通过”的环境性 FAIL；不改变产品语义、不新增
catalog/lock/发布服务、不复制组件实现。

| 文件 | 改动 |
| --- | --- |
| `scripts/check-repo-conventions.py` | 读取 `.gitmodules`/`AGENTS.md` 显式 `encoding="utf-8"`（原默认 GBK，在中文 Windows 上解码失败） |
| `scripts/check-dev-secrets.py` | 凭据模式临时文件改为“写盘后关闭”，避免 Windows 上 `delete=True` 临时文件被独占导致 `git grep -f` 退出 128（原结果被降级为 UNVERIFIED）；补 UTF-8 子进程解码 |
| `scripts/acceptance-stdlib.py`、`candidate-notify.py`、`impact.py`、`reconcile-releases.py`、`webhook-adapter.py`、`integration.sh` | 所有文本读写显式 UTF-8；`integration.sh` 内嵌 Python 同步修正 |
| `tests/integration/support.py`（新增） | 测试辅助：Windows 只读 `.git` 对象的稳健 `rmtree`、symlink 能力探测 |
| `tests/integration/test_layout.py`、`test_build_stdlib.py`、`test_repo_conventions.py`、`test_candidate_notify.py`、`test_webhook_adapter.py` | 夹具统一 UTF-8；只读对象删除走 `support.rmtree`；symlink 负例在无创建权限时显式 `skipTest`（Linux CI 仍覆盖），NFC 负例保留独立断言 |

未改动：`components.toml`、`.gitmodules`、各组件 gitlink、任何发布脚本的判定语义。

## 2. 本机真实复核结果

环境：Git 2.46.0.windows.1、Python 3.12.7、Rust 1.100.1
(`x86_64-pc-windows-msvc`)、cargo 1.100.1、VS 2022 17.11.3（MSVC 19.41）、
Node 22.9.0、Git Bash 5.2.26。Rust 1.100.1 与组件 CI 的 `rust:1.100` 镜像同代。

35 个子模块全部检出到根 gitlink 固定提交（`git submodule status` 无
`+`/`-`/`U`）；根工作树在改动前干净。

```text
python3 scripts/check-layout.py                          PASS  (exit 0)
python3 scripts/check-layout.py --checkouts              PASS  (exit 0, 35 个固定提交)
python3 scripts/check-repo-conventions.py                PASS  (38 components, exit 0)
python3 -m unittest discover -s tests/integration        OK    (116 tests, 2 skipped, 222.5s, exit 0)
python3 scripts/check-dev-secrets.py                     PASS  (36 repos, 4 credential values, exit 0)
bash -n scripts/integration.sh                           PASS  (exit 0)
python3 scripts/check-layout.py --active-entries         输出 16 个 active 验收入口
```

两项 skip 均为“Windows 账户无 symlink 创建权限”，skip 原因显式写入日志：

```text
test_symlink_entry_is_rejected ... skipped 'creating symbolic links needs Windows Developer Mode'
test_rejects_a_symbolic_entry ... skipped 'creating symbolic links needs Windows Developer Mode'
```

Bundle 由根唯一生产者按固定 gitlink 生成：

```text
python3 scripts/build-stdlib.py --out .build/stdlib
name=marqdo-stdlib version=0.3.0
tree_digest=sha256:4e47b0ff4b1e17d252cc74f20837014298fed4831050d65ca0c69f9cbdac55e9
aliases_digest=sha256:5f513c0fdbb3c1e9829be3c9fa23a2d1e89cb8510073fb5eb1e8e2f5265a83bb
root_commit=857914a88d720fcb4a2bad8cee7ddec99e2ed420
```

## 2.1 平台 CI（Linux，真实流水线）

**CI/CD 只在 Woodpecker（`ci.cflmy.cn`）执行；Gitea 仅作为代码、Issue/PR 与
Release/资产索引的来源，不承担任何 CI/CD 职责。** 本记录与本仓库工作流均遵守
该边界（`.gitea/` 下只有 Issue/PR 模板，没有 Actions 或其它 Gitea 流水线）。

本分支 PR [#86](https://git.cflmy.cn/cflmy/marqdo/pulls/86) 的 eco 流水线
[#479](https://ci.cflmy.cn/repos/6/pipeline/479) 在 Linux 上成功（commit
`6a728d2`，与本节本地结果同树）：

```text
pipelines/479 eco: clone=success layout=success checkouts=success
                   candidate=success app=success  -> success
layout   = check-layout.py + tests/integration（本记录所列 116 项）
checkouts= 递归固定提交 + check-repo-conventions.py
candidate= scripts/integration.sh（单一 CLI/Worker/Bundle 制品 + 全部 active 消费方）
app      = MQDH Node lane（同一候选 CLI/Bundle）
```

main 上一次 push 流水线 [#449](https://ci.cflmy.cn/repos/6/pipeline/449) 在
`857914a` 上同样是 success，说明本分支没有引入根生态回归。

同一时段 `release-reconcile` cron 流水线持续失败：最近 50 条流水线中有 46 条
cron 为 failure（约覆盖 23 小时），失败步骤是 `reconcile`（exit 1），`clone`
成功。即 #85 要求的“根仓通过现有 Gitea/Woodpecker 协调机制自动发现 Beta 及
发行证据”（C05/C07）当前自动化不可用；失败原因（对账账号身份、受保护分支上下文
或 Secret）在 CI 日志不可读的情况下记为 **UNVERIFIED**，不能据此伪造通过。

该 cron 还与 `main` 分支上的 PR 流水线共享并发组：cron 启动会取消仍在运行的
PR eco 流水线。PR #86 的 docs-only 提交 `a5e3892` 的流水线
[#481](https://ci.cflmy.cn/repos/6/pipeline/481) 因此在 `app` 阶段变为 killed
（此前 `layout`/`checkouts`/`candidate` 已 success）；实质代码提交 `6a728d2` 的
[#479](https://ci.cflmy.cn/repos/6/pipeline/479) 是完整 success。因此 C05/C07 的
阻塞不只来自 cron 失败，还包括它破坏同分支 PR 的 CI 结果。

## 3. 原生 Windows CLI 构建与运行（cli gitlink `afea4f9`）

```text
MARQDO_BUILD_SOURCE_SHA=afea4f947473ae4cd5688e53a6545cce7f327b2f
cargo build --release --locked -p marqdo-cli -p marqdo-provider-worker
Finished `release` profile [optimized] target(s) in 3m 07s
```

| 制品 | 大小 | SHA256 |
| --- | --- | --- |
| `marqdo.exe` | 10,065,408 | `A73616CB23600341715BE1DC2B11BA3E83CFCB776B24EAFB2B1CDD9585B0C900` |
| `marqdo-provider-worker.exe` | 309,248 | `0B9B8A74B1675A12AB769E62F24FF038A44E2E7807FDA95DA2F8772835E3CA2C` |

以“相邻 `stdlib/` = 上节 Bundle”的安装布局冷运行：

```text
marqdo --version                       -> marqdo 3.0.0-rc.6
marqdo inspect --environment --json    -> platform.family=windows, arch=x86_64,
                                          strict.state=unavailable
                                          ("no verified Windows job-object/appcontainer adapter"),
                                          bundle 0.3.0 status=verified
                                          tree_digest=sha256:4e47b0ff…,
                                          producer.source.sha=afea4f94…,
                                          worker.source_sha=afea4f94…, worker.status=present,
                                          protocols.analysis=3
marqdo check hello.mq.md               -> checked 1 module(s): ok
marqdo run hello.mq.md                 -> 你好，Marqdo
```

这证明 Windows 原生构建、运行、Bundle 相邻校验与源码身份内嵌在固定提交上可工作；
它不把 Windows 提升为受支持发行平台，也不产生 Release 资产。

## 4. 公共 Beta 发版判定（marqdo#85）

对当前根固定组合执行真实发布对账与发行身份核验（无写入）：

```text
python3 scripts/reconcile-releases.py --plan
schema=marqdo.release-reconcile.v1 root_sha=857914a… scan_complete=true
repositories=37 releases=13
counts: blocked=11 historical-baseline=1 tracked=1
dispatch_status=disabled
```

独立下载 `marqdo-cli v3.0.0-rc.6` 的 Release 资产复核：

```text
tag v3.0.0-rc.6 -> commit 63776735e924ade279cdf59d5c733dc24bfdabbb
asset size=4888636
asset sha256=8dc0b006302e03c23451b8ea9f8a0fcdae8bf67c80c546bee2434bf69755bfe3
.sha256 文件与 release-evidence.json 记录一致（index sha256=66f0e327…）
```

发行身份与根固定组合不一致，这是发版阻塞的核心事实：

- 根 gitlink `cli=afea4f9…`，而 rc.6 源为 `63776735…`；根组合中新提交无对应 Release。
- rc.6 `release-evidence.json` 的六个 std 依赖
  （`4907652/848af7a/63bcea5/e18b0b1/053ddb0/c2a7d32`）与根当前 std gitlink
  （`3c93856/bcaa3b3/91a4f8e/eb6432f/a202a89/cf359b9`）均不同。
- 其余组件发行无法被对账接受：view/lint/knowledge 缺 `release-evidence.json`
  （`release evidence index missing`），prove 无/多余资产，std-text 缺同 SHA 组件 CI。
- 主仓库在本次发布前没有任何公开 Release（Gitea releases 为空），也没有根级
  `release-acceptance` 记录或公开发行数据投影。发布后的权威记录见
  [`docs/release-acceptance/`](../release-acceptance/) 与根 Release `v3.0.0-rc.7`（§5.2）。

按 #85 分组统计（发布前、全量口径；发布后的范围化状态见 §5.2）：
✅ PASS 5 / 🟡 PARTIAL 16 / ❌ MISSING 10。关键阻塞：

| 组 | 关键阻塞 |
| --- | --- |
| A 政策与范围 | 根尚无 Beta 范围政策与接受记录；无按影响分类的 blocker 清单 |
| B 真实发行 | 受支持平台（Linux）的验收未在本机重跑；组件发行与根 gitlink 不同身份；Bundle 0.3.0 无已发布资产 |
| C 主仓集成 | Linux 候选集成（pipeline #479）已通过，但无按产品/平台范围选择的入口与根接受记录；`release-reconcile` cron 连续失败；无公开发行数据投影 |
| D 官网交付 | `https://marqdo.com` 可访问且下载/发行页存在，但公开数据入口 `/data/current.json` 返回 404；无已核验 Beta 可展示，撤回传播未验证 |
| E 后续跟踪 | 无根级 BR-F1/F2/F3 平台/延期任务表与 Beta 反馈追踪入口 |

## 5. 结论

### 5.1 全量门禁判定

全量 Stable/无条件发部门禁**未满足**：strict L1 disposable-VM PASS、dedicated-node
性能 PASS、Windows/macOS 原生运行、安装包签名、MQDH/AI 真实验收仍然是
`UNVERIFIED`/`UNSUPPORTED`。因此**不能宣称全生态 Stable 或全平台 Beta 已覆盖**。

### 5.2 首个公共预发布已由维护者完成（`v3.0.0-rc.7`）

#85 的范围化政策已落到 main（提交 `7d29fa2`）：

- 唯一现行政策：[`docs/RELEASE-POLICY.md`](../RELEASE-POLICY.md)；
- 接受记录：[`docs/release-acceptance/marqdo-linux-x86_64-3.0.0-rc.7.json`](../release-acceptance/marqdo-linux-x86_64-3.0.0-rc.7.json)；
- 公开投影生产者：[`scripts/project-release.py`](../../scripts/project-release.py)（派生
  `/data/current.json` 指针与不可变快照，SHA/资产/Bundle 不匹配即 fail-closed）。

根 Release [`v3.0.0-rc.7`](https://git.cflmy.cn/cflmy/marqdo/releases/tag/v3.0.0-rc.7)
（RC 渠道，tag → `7d29fa2`）发布 `release-acceptance.json`、`current.json`、
快照 JSON、`reconcile-report.json`、`release-gates.json` 与 cold-install/extension/perf
证据。组件 CLI `v3.0.0-rc.7`（源 `63562d8`，Linux 归档
sha256 `10714820…`）由同 SHA Woodpecker pipeline 176 验收，根 gitlink 已 pin 到该源。

本次接受范围：`marqdo` 基础发行 / Linux x86_64 glibc ≥ 2.39。排除项（各自有
`UNVERIFIED`/`UNSUPPORTED` 状态与 tracker）：Windows/macOS 原生、strict L1 PASS、
dedicated-node 性能、安装包/元数据签名、自动更新、MQDH/AI 与各 Tool/Ext 发行、
官网生产 `/data/` 托管。

### 5.3 本分支早期 `v3.0.0-beta.1` 快照（已不推荐）

在 `rc.7` 接受记录出现前，本分支为打破“官网无内容可消费”的循环，曾发布
`v3.0.0-beta.1`（tag → `857914a`，推荐 CLI `3.0.0-rc.6` 归档，附
`public-beta.json`）。该快照已被 `rc.7` 接受记录取代：其 Gitea Release 说明已标注
superseded，不再作为推荐入口；tag 与已上传资产保持不可变，仅作历史。主仓库不再
维护第二份发行记录——权威数据是 `docs/release-acceptance/` 与根 Release 资产。

未验证（UNVERIFIED，不得当作 PASS）：

- Windows/macOS 原生构建、运行、安装与 ABI；本机 Windows 构建/runtime smoke 仅是
  开发机证据，不是发布平台验收；
- Linux disposable-VM strict L1、dedicated-node 性能、真实模型服务；
- 官网生产 `/data/current.json` 托管、匿名下载/摘要/安装 smoke 与撤回演练；
- symlink 拒绝负例在 Windows 上显式 skip，Linux CI 仍覆盖。

## 6. 后续最小真实路径

1. 官网（#83/#84）消费根投影 `/data/current.json` 与快照，完成生产部署、匿名
   下载/摘要/安装 smoke 与撤回演练；
2. 从 rc.7 之后的候选补 Windows/macOS 原生 lane、strict VM 与 dedicated-node
   证据，逐平台扩大已接受范围；
3. 各 Tool/Ext/MQDH 按自身工单独立发行，不阻塞 `marqdo` 基础发行；
4. 未达标项保留真实状态与 tracker，不因首发关闭而丢失。
