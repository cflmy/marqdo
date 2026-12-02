# Windows x86_64 实验性分发记录（2026-12-02）

Date: 2026-12-02.
性质：**experimental（维护者批准的受限实验分发），不是受支持发行。**
源码：`cflmy/marqdo-cli` 提交 `63562d8ff5b40334366761ff4d3644d0dd5b458d`
（与官方 Linux `v3.0.0-rc.7` 相同源码）。
Release：https://git.cflmy.cn/cflmy/marqdo-cli/releases/tag/v3.0.0-rc.7-windows.1

## 1. 为什么单独记录

官方 [`v3.0.0-rc.7`](https://git.cflmy.cn/cflmy/marqdo/releases/tag/v3.0.0-rc.7)
接受范围只有 Linux x86_64；`docs/release-acceptance/marqdo-linux-x86_64-3.0.0-rc.7.json`
把 Windows 记为 `UNVERIFIED`/不提供下载。为让 Windows 用户提前试用并反馈，
维护者批准在组件仓发布一个 `experimental` 归档；它**不进入**根仓公开发行投影的
推荐组合，也不改变 `docs/RELEASE-POLICY.md` 的平台支持状态。

## 2. 构建与验证（Windows 11 开发机，真实执行）

```text
OS/CPU     Windows 11 10.0.22631, Intel i7-1360P, x86_64
toolchain  rustc/cargo 1.100.1 (msvc host), MSVC 19.41 / VS 2022 17.11
source     cli 63562d8ff5b40334366761ff4d3644d0dd5b458d
build      MARQDO_BUILD_SOURCE_SHA=<source> cargo build --release --locked \
             -p marqdo-cli -p marqdo-provider-worker        (natively on Windows)
bundle     scripts/build-stdlib.py -> marqdo-stdlib 0.3.0
             tree sha256:4e47b0ff…, aliases sha256:5f513c0f…
```

归档冷解压后（不含构建目录）实测：

```text
marqdo --version                       -> marqdo 3.0.0-rc.7
marqdo inspect --environment --json    -> platform windows/x86_64,
                                          strict.state=unavailable
                                          ("no verified Windows job-object/appcontainer adapter"),
                                          bundle 0.3.0 status=verified,
                                          producer.source.sha=63562d8…,
                                          worker.source_sha=63562d8…, worker.status=present
marqdo check hello.mq.md               -> checked 1 module(s): ok
marqdo run hello.mq.md                 -> 你好，Marqdo rc.7
```

## 3. 归档身份

| 项 | 值 |
| --- | --- |
| 文件 | `marqdo-3.0.0-rc.7-x86_64-pc-windows-msvc.zip` |
| 大小 / SHA256 | 4,086,877 bytes / `af65880c6f81605dc781fd5cda84a1508229908b451fedde3b98e3e71cb7add0` |
| 匿名下载复核 | 200，大小与 SHA256 与发布记录一致 |
| 归档内 `marqdo.exe` | 10,065,408 bytes，sha256 `f1280c08…` |
| 归档内 `marqdo-provider-worker.exe` | 309,248 bytes，sha256 `bc86fa1e…` |
| `RELEASE_INFO.json` | `target_triple=x86_64-pc-windows-msvc`、`platform_support=experimental`、`supported_platforms=[]` |
| 机器可读记录 | Release 资产 `windows-experimental.json` |

归档内容：两个 `.exe`、完整 `stdlib/` Bundle、`LICENSE-APACHE`、`README.md`、
`RELEASE_INFO.json`、`SOURCE_SHA`、`WINDOWS-EXPERIMENTAL.md`。构建脚本为一次性的
维护者打包步骤（确定性 zip，固定时间戳），**不是**新增的常设发布服务，也没有把
Windows 构建塞进主仓库或替代组件发布链路。

## 4. 明确的边界

- 不是组件 CI 产物，未签名；SHA256 只证明完整性，不是发布者身份。
- Windows 原生 plugin/provider/worker ABI 仍为 `UNSUPPORTED`。
- Windows `strict` 明确 `unavailable`，fail-closed，不静默降级。
- 不承诺与 Linux rc.7 等价的安装/性能/安全验收、签名或自动更新。
- 不进入根仓推荐组合；Linux x86_64 `v3.0.0-rc.7` 仍是官方推荐发行。
- 后续 Windows 原生 lane、ABI 与正式支持由
  [marqdo-cli#26](https://git.cflmy.cn/cflmy/marqdo-cli/issues/26) 跟踪。
