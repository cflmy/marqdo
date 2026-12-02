# MQDH Windows x86_64 实验性分发记录（2026-12-02）

Date: 2026-12-02.
性质：**组件独立 experimental 分发**；不是根仓已接受范围，也不改变 MQDH 的
Linux supported 状态。

## 1. 组件发行事实

- 组件：`cflmy/marqdo-app-harness`（MQDH）
- 版本：`0.1.0-beta.1`（组件版本）
- 实验 tag：`mqdh-win-experimental-2026-12-02`（**不匹配** `mqdh-v<version>`，
  因此不进入应用内更新候选）
- Release：<https://git.cflmy.cn/cflmy/marqdo-app-harness/releases/tag/mqdh-win-experimental-2026-12-02>
- 构建源提交：`6b970439f52eb1a956fb70a4207f33048ef064c5`（分支
  `codex/windows-distribution`；PR
  [marqdo-app-harness#24](https://git.cflmy.cn/cflmy/marqdo-app-harness/pulls/24)）
- 归档：`marqdo-harness-0.1.0-beta.1-x86_64-pc-windows-msvc.tar.gz`，
  684,093,946 bytes，sha256
  `c647e13e5e4658facbc9c064c41b4b845fdf78121be38f786f8dfddb9da9bb9d`
- 发行证据资产：`mqdh-release.json`、`release-evidence.json`、`package-evidence.json`
- 组件证据记录：
  [docs/mqdh/evidence/2026-12-02-windows-experimental.md](https://git.cflmy.cn/cflmy/marqdo-app-harness/src/branch/codex/windows-distribution/docs/mqdh/evidence/2026-12-02-windows-experimental.md)

## 2. 真实本机验证（Windows 11 x64，开发机）

```text
pnpm run build                                  -> 10/10 gates PASS
node --test .../platform|release|install-root   -> 10 passed / 0 failed
tar -xzf <archive> -> install.ps1               -> installed 0.1.0-beta.1 (6b970439f52e)
<prefix>\bin\mqdh.cmd --version                 -> mqdh 0.1.0-beta.1
<prefix>\bin\mqdh.cmd doctor --json             -> schema=marqdo.mqdh.doctor,
                                                   target=x86_64-pc-windows-msvc,
                                                   supported=true, node=v24.22.3
<prefix>\bin\mqdh.cmd --dump-config             -> PASS（1371 行 mqdh profile）
便携 mqdh.cmd --version                          -> PASS
```

归档由组件仓的 `scripts/package-windows.ps1` 生成：生产依赖 hoisted、去除
workspace 链接农场、内置 Node 24、安装脚本与版本指针；Windows profile 链接使用
junction（普通账户无需 Developer Mode）。

## 3. 与根仓接受范围的关系

- 根仓 [`docs/RELEASE-POLICY.md`](../RELEASE-POLICY.md) 与
  `docs/release-acceptance/mqdh-linux-x86_64-0.1.0-beta.1.json` 接受的 MQDH
  范围仍是 **Linux x86_64**；Windows 在该记录中保持 `UNVERIFIED`/不推荐。
- 本实验分发**不进入** `/data/current.json` 推荐/快照，不作为官网普通下载推荐；
  官网如需展示实验区，必须明确 experimental 且不混入 supported 平台选择。
- 根仓接受 Windows 需要：原生 Windows CI lane、安装/启动/核心路径真实验收、
  签名策略与撤回演练；到期前继续由
  [marqdo-app-harness#2](https://git.cflmy.cn/cflmy/marqdo-app-harness/issues/2)
  与 [marqdo#90](https://git.cflmy.cn/cflmy/marqdo/issues/90)（M6）跟踪。

## 4. 明确边界

- 未签名；SHA256 只证明完整性。
- 无原生 Windows CI lane；构建与冷安装证据来自维护者开发机。
- 应用内 Windows 自动更新未验证；更新方式为手动下载并运行 `install.ps1`。
- 真实模型 E2E、第二台干净 Windows 主机、浏览器工作台截图验收未执行。
- 不覆盖/不改写已发布资产；后续版本使用新的不可变 tag。

## 5. 与平行工作的边界

同一日期的 MQDH Linux Beta（`mqdh-v0.1.0-beta.1`，根接受记录
`docs/release-acceptance/mqdh-linux-x86_64-0.1.0-beta.1.json`）由独立的发行链路
负责；本记录只补充 Windows 实验分发事实，不复制其数据、不改变其接受结果。

## 6. 发行分层（对齐 marqdo#96）

按 [marqdo#96](https://git.cflmy.cn/cflmy/marqdo/issues/96) 的组件独立发行原则：

- 本次只在 `marqdo-app-harness` 本仓构建 Product artifact（Node 运行时 + 应用
  资源 + 打包/安装器）；**未重新编译** CLI/Worker/Stdlib/Ext，也未触发或等待
  其它组件/根生态全量发布。
- MQDH 运行时（CLI `v3.0.0-rc.7` + Bundle 0.3.0）仍是独立制品，由用户确认后经
  `mqdh bootstrap` 从官方 Release 安装；MQDH 组件版本不推导运行时版本。
- 本实验包是**组件发行事实**，不是根推荐组合，也不是“基础安装组合
  （Distribution Artifact）”。基础安装组合的独立身份与装配入口由 #96 M3
  确认；Windows 如需进入该组合，需单独接受，不能沿用本实验包。
- 后续 Windows 修复/新构建只产生新的不可变 MQDH 组件版本与 tag，不要求 CLI、
  Stdlib Bundle 或其它组件同步改版。
