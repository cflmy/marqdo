# 公共 Beta 1 发行记录（2026-12-02）

Date: 2026-12-02.
Root release: `v3.0.0-beta.1`（prerelease，Beta 渠道），tag 指向
`857914a88d720fcb4a2bad8cee7ddec99e2ed420`（main）。
Gitea Release: https://git.cflmy.cn/cflmy/marqdo/releases/tag/v3.0.0-beta.1

本记录按 [marqdo#85](https://git.cflmy.cn/cflmy/marqdo/issues/85) 的范围化
Beta 政策发布：**只承诺已通过真实验收的产品、平台与能力范围**，未纳入范围
继续延期并保留责任工单，不用“全生态未全绿”阻塞已合格范围。

## 1. 发行范围

| 项 | 值 |
| --- | --- |
| 产品 | `marqdo-base`（Marqdo CLI 基础发行） |
| 渠道 / 版本 | Beta / `v3.0.0-beta.1`（根发行版本） |
| 平台 | Linux x86_64（`x86_64-unknown-linux-gnu`，glibc ≥ 2.39） |
| 推荐二进制 | Marqdo CLI `v3.0.0-rc.6`，源 `63776735e924ade279cdf59d5c733dc24bfdabbb` |
| 归档 | `marqdo-3.0.0-rc.6-x86_64-unknown-linux-gnu.tar.gz`，4,888,636 bytes |
| 归档 SHA256 | `8dc0b006302e03c23451b8ea9f8a0fcdae8bf67c80c546bee2434bf69755bfe3` |
| 内置 Bundle | `marqdo-stdlib 0.2.0`，tree `sha256:db905508…`，aliases `sha256:5f513c0f…` |
| 机器可读记录 | Release 资产 `public-beta.json`（本仓镜像 `docs/releases/public-beta-1.json`） |

## 2. 本次承诺的能力

- CLI 静态检查、运行与函数调用（Linux x86_64）。
- 归档内置已验证 `marqdo-stdlib 0.2.0`，含 `print/打印` 官方别名。
- 归档 smoke、archive-only Ubuntu 24.04 冷安装、冻结外部扩展一致性 7/7：
  记录在 CLI `3.0.0-rc.6` 的发布记录与 CLI issue #22。
- 同 SHA 组件 CI（Woodpecker `repos/1/pipeline/149`）与归档自描述身份
  （`RELEASE_INFO.json`/`SOURCE_SHA`）。
- 根仓 `857914a` 的 Linux 生态候选 CI 全绿（Woodpecker `repos/6/pipeline/449`）。

## 3. 本次不承诺（延期项）

Windows/macOS 原生构建与安装、MQDH 与真实模型、View/Lint/Knowledge/Prove
发行、AI 模型服务、strict L2、安装包与元数据签名、自动更新、未随归档分发的
扩展，以及“用根 `857914a` 源码重新构建的二进制”。延期项与责任工单见
`docs/releases/public-beta-1.json` 的 `deferred` 与 `scope.not_promised`。

## 4. 发布验证（本机真实执行）

```text
GET  /api/v1/repos/cflmy/marqdo/releases/176
     tag_name=v3.0.0-beta.1, prerelease=true, draft=false
GET  /api/v1/repos/cflmy/marqdo/git/refs/tags/v3.0.0-beta.1
     annotated tag 42945a6 -> commit 857914a88d720fcb4a2bad8cee7ddec99e2ed420
GET  release asset public-beta.json  sha256=334557f5efdd0ad871fcc77a0056c826853f94bfef2bf326cbbfa31ab430960b
     （与上传前本地文件一致）
HEAD 组件归档下载地址（匿名）  200, Content-Length: 4888636
     与 public-beta.json/release-evidence 记录一致
```

归档内 `RELEASE_INFO.json` 记录 `source_sha=63776735…`、`product_version=3.0.0-rc.6`、
`supported_platforms=[x86_64-unknown-linux-gnu]`，与发布记录一致；二进制摘要：

```text
marqdo                  sha256 4f12e6b8a2edb327c0d9ab6165f74e8e88a01b05350527e3aade6f52d4f7a06c
marqdo-provider-worker  sha256 aa9cbc0082674f3d21d6e6cd1ad3def41e08c07a147bbd24dd87f3d8a58b50fe
```

## 5. 边界与下一轮

- 本记录是**Beta 渠道**发行：不构成 Stable `3.0.0` 承诺，不承诺 LTS。
- 组件仍按自身 SemVer 保持 RC 预发布身份；根发行版本与组件版本是两条独立轴。
- 下一轮 Beta 的目标：从根接受组合 `857914a` 构建并发布官方 Linux 归档；
  同时按平台补 Windows/macOS 原生 lane 与各自的验收入口。
- 官网消费（`marqdo-site` P0 站点与下载中心）与自动部署由官网工单
  [marqdo#83](https://git.cflmy.cn/cflmy/marqdo/issues/83) /
  [#84](https://git.cflmy.cn/cflmy/marqdo/issues/84) 负责；本 Release 提供其
  可消费的真实发行与 `public-beta.json` 数据。
