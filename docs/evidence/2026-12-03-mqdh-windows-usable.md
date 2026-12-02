# MQDH Windows x86_64 可用实验版记录（2026-12-03）

Date: 2026-12-03.
性质：**组件独立 experimental 分发**；不是根仓接受范围，不改变 MQDH 的 Linux
supported 状态。

## 1. 组件发行事实

- 组件：`cflmy/marqdo-app-harness`（MQDH）
- 版本：`0.1.0-beta.1`（组件版本）
- 实验 tag：`mqdh-win-experimental-2026-12-03`（不匹配 `mqdh-v<version>`，
  不进入应用内更新候选）
- Release：<https://git.cflmy.cn/cflmy/marqdo-app-harness/releases/tag/mqdh-win-experimental-2026-12-03>
- 构建源提交：`0d3a9c4369a49244b3405998fa62ee851550cd88`（分支
  `codex/windows-distribution`；PR
  [marqdo-app-harness#24](https://git.cflmy.cn/cflmy/marqdo-app-harness/pulls/24)）
- 归档：`marqdo-harness-0.1.0-beta.1-x86_64-pc-windows-msvc.tar.gz`，
  688,136,852 bytes，sha256
  `6bb1580c259563a6d791f9ae526ac3172463716e82a95d6c4b9507748cf58e34`
  （发布为 4 个分卷 + 下载脚本）
- 内置离线运行时：`marqdo-3.0.0-rc.7-x86_64-pc-windows-msvc.tar.gz`
  （4,060,223 bytes，sha256 `182a07c7…`，源 `63562d8…`，CLI + Worker +
  `marqdo-stdlib 0.3.0`，含 `RELEASE_INFO.json`/`SOURCE_SHA`）
- 发行证据资产：`mqdh-release.json`、`release-evidence.json`、`package-evidence.json`
- 组件证据记录：
  [docs/mqdh/evidence/2026-12-03-windows-usable.md](https://git.cflmy.cn/cflmy/marqdo-app-harness/src/branch/codex/windows-distribution/docs/mqdh/evidence/2026-12-03-windows-usable.md)

## 2. 可用性验证（Windows 11 x64，开发机）

```text
归档冷解压 -> install.ps1            -> installed 0.1.0-beta.1 (0d3a9c4369a4)
mqdh bootstrap --json               -> status=ready（自动使用内置 runtime-deps，无网络）
  environment cli-3.0.0-rc.7-182a07c798ef
  cli_path marqdo.exe, worker_path marqdo-provider-worker.exe
  bundle sha256:4e47b0ff…, source_sha 63562d8…
  smoke: 真实 check + call 阶乘(n=5) = 120
mqdh doctor --json                  -> runtime installed（overall=warn：Tool 缺 Windows 归档）
mqdh --dump-config                  -> PASS（1371 行）
便携 mqdh.cmd --version              -> mqdh 0.1.0-beta.1
```

从压缩归档合并校验（4 个分卷）后 SHA256 与记录一致。

## 3. 与根仓接受范围的关系

- 根仓 [`docs/RELEASE-POLICY.md`](../RELEASE-POLICY.md) 与
  `docs/release-acceptance/` 当前接受的 MQDH 范围仍是 Linux x86_64；Windows
  保持 `UNVERIFIED`/不推荐。
- 本实验分发不进入 `/data/current.json` 推荐/快照；官网只能以 experimental 展示。
- 根接受 Windows 仍需：原生 Windows CI lane、Knowledge/View Tool 的 Windows
  归档（或明确排除）、签名策略与第二台干净主机回归；跟踪
  [marqdo-app-harness#2](https://git.cflmy.cn/cflmy/marqdo-app-harness/issues/2)
  与 [marqdo#90](https://git.cflmy.cn/cflmy/marqdo/issues/90)（M6）。

## 4. 边界与发行分层（#96/#102）

- 只在 `marqdo-app-harness` 本仓构建；未重新编译 CLI/Worker/Stdlib/Ext，未触发
  根仓或其它组件构建；CLI/Worker/Bundle 来自组件构建并经 `RELEASE_INFO.json`
  校验。
- 应用、运行时与组合身份是不同事实；本包不改变 Linux MQDH 的接受结果，也不
  改变 CLI 的 supported 平台声明（Windows 运行时仍是 experimental 资产）。
- 后续修复产生新的不可变 MQDH 实验 tag；不回写已发布资产。

## 5. 前序记录

`2026-12-02-mqdh-windows-experimental.md` 记录的上一版只能启动壳、bootstrap 运行时
链路不通；本记录取代其 Windows 可用性结论，前序文档保留为历史证据。
