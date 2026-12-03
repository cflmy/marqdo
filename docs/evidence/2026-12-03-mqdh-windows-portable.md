# MQDH Windows x64 正式便携 ZIP 记录（2026-12-03）

Date: 2026-12-03.
性质：组件独立 experimental 分发；不是根推荐，也不改变 MQDH 的 Linux supported 状态。

## 1. 发行事实

- 组件：`cflmy/marqdo-app-harness`（MQDH `0.1.0-beta.1`）
- 实验 tag：`mqdh-win-portable-2026-12-03`（不匹配 `mqdh-v<version>`，不进入应用内更新候选）
- Release：<https://git.cflmy.cn/cflmy/marqdo-app-harness/releases/tag/mqdh-win-portable-2026-12-03>
- 资产：`MQDH-0.1.0-beta.1-win-x64.zip`，832,861,190 bytes，sha256
  `9b090fb5fc0aec8179d67f8fc6bd1543dd3412474a0c582230d756643765c32f`
- 发行源：`marqdo-app-harness` `0dd4bb5edf10d726cddefff78c4bdab1e1b43b8f`（已合入 `main`）
- 应用构建树：`0d3a9c43…`（Windows 构建，内置离线运行时 CLI rc.7 + Bundle 0.3.0）
- 启动器：`MQDH.exe`（Windows GUI 子系统，无控制台）；`MQDH.exe --stop` 退出后台服务
- 组件证据：`docs/mqdh/evidence/2026-12-03-windows-portable.md`；
  `mqdh-release.json`、`release-evidence.json`（format `portable-zip`）、`package-evidence.json`

## 2. 用户路径

```text
下载单个 ZIP -> 解压 -> 双击 MQDH.exe
  -> 启动器离线 bootstrap CLI/Worker/Bundle
  -> 打开继承的 DSH Web UI（工作台 HTTP 200）
退出：MQDH.exe --stop
```

不需要终端、`install.ps1` 或分卷脚本；用户数据默认 `%LOCALAPPDATA%\MQDH\data`。
前端按维护者评审**大部分继承 DSH**，仅少量品牌化；Logo/主题/图标与 EXE 安装器、
桌面/开始菜单集成、签名、原生 Windows CI lane 仍由
[marqdo-app-harness#25](https://git.cflmy.cn/cflmy/marqdo-app-harness/issues/25) 跟踪。

## 3. 验证

- 冷解压 ZIP（SHA256 匹配）→ 双击 `MQDH.exe`：启动器 GUI 子系统（PE subsystem=2），
  首次启动离线 bootstrap 成功（环境 `cli-3.0.0-rc.7-182a07c798ef`，Bundle `sha256:4e47b0ff…`，
  真实 check/call smoke=120），工作台 `http://127.0.0.1:<port>/?token=…` HTTP 200。
- `package-evidence.json` 记录 ZIP/启动器/冷启动结果；`release-evidence.json` 绑定
  CLI 依赖源 `63562d8…` 与格式 `portable-zip`。

## 4. 边界

- 未签名；无原生 Windows CI lane；应用内 Windows 更新未验证；Knowledge/View Tool 缺
  Windows 归档，bootstrap 显式 skipped；未做第二台干净主机验证。
- 不进入根推荐组合；官网/投影不能把 Windows 标为 supported，只能作为 experimental 展示。
- 发行分层按 marqdo#96/#102：只在 app-harness 本仓打包，CLI/Worker/Bundle 来自组件构建
  并经 `RELEASE_INFO.json` 校验；未重编译 CLI/Stdlib/Ext，不触发根仓或其它组件构建。

## 5. 前序记录

`2026-12-03-mqdh-windows-usable.md` 记录的是 tar.gz 实验形态（已由本 ZIP 取代）；
本记录是当前 Windows 正式便携发行事实。
