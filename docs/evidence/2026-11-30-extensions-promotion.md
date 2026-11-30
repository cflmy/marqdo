# 扩展组件候选固定（2026-11-30）

本轮把两个已完成组件级开发的扩展仓提交固定到主仓库 gitlink。二者 catalog 仍为
`planned`、未登记 `entry`，因此**不计完成率、不进入 base 发行、不被根集成计划
当作 active**；本记录只证明根固定了真实开发候选，不冒充激活或发布。

## 1. 固定表

| 组件 | 路径 | 旧 gitlink | 新 gitlink | 组件证据 |
|---|---|---|---|---|
| ext-http | `extensions/http` | `a42db22…` | `bc5db3bdc8680776f03d089ad6648220a6ccd1c8` | PR #14 + #15 合并；#13 字节预算修复、#3 真实 loopback 领域测试（同一程序两次真实 HTTP/1.1 交换、非 ASCII、请求记录断言）；组件测试 2/2 PASS；仓库 CI push #25 / PR #26 success |
| ext-ai | `extensions/ai` | `4d2c3e4…` | `09e6eaf560cf8c890f71af1525cdc2e59773af5a` | PR #6 + #7 合并；HTTP pin merged；39 fixture cases PASS；真实模型 smoke PASS；AI-U1 候选闭环（`document.outline`/`read` + classify，CLI #24 合并 `afea4f9`）；组件 CI push #11 / PR #12 success |

## 1.1 本轮追加的两项真实证据

- `ext-http#3`：`tests/loopback.mq.md` + `scripts/loopback_server.py` 在同一消费者
  程序中完成两次真实 HTTP/1.1 交换（GET `/one` 200、POST `/two` 201、非 ASCII
  正文），请求记录 method/path/body 逐项断言；CLI 通用
  `resource.open/read/write` + 显式 `--allow-net 127.0.0.1`。组件 CI #25/#26
  success。
- `ext-ai#2`（AI-U1）：候选 lane `document_cycle` 基于 CLI #24 `afea4f9` 完成
  「outline 选锚点 → 精确读取 → classify 判断 → 结构化结果」；默认 39 cases
  仍 PASS，候选 lane 与默认 CI 分离（默认镜像尚无 `document.*`）。组件 CI
  #11/#12 success。

## 2. 未激活/未发布事实

- `extensions/http`、`extensions/ai` 在根 catalog 仍 `state = "planned"`，没有
  `entry`，不进入默认 Bundle/发行组合。
- `ext-ai` 仍保留严格 JSON 词法临时守卫：官方 Bundle 0.3.0 已提供
  `json.严格解析`，但组件 CI 镜像仍发布 Bundle 0.2.0；切换保留为后续独立 PR，
  不伪造为 CI 已验证。
- `ext-http#3` 的真实 loopback 领域测试已交付；根 explicit-package 门禁需在
  激活/根组合候选固定后复跑（本提交只固定 planned gitlink）。
- ext-ai AI-U1 候选闭环已交付；默认镜像切换与 I08 计算/解释部分仍 PARTIAL。
- 14 个 planned 扩展仓的准入决定已合并到各自 main（PR #2），本提交不批量改其根
  gitlink；保持 planned。
- ext-web 领域 gitlink 不变：同候选 Design/Preview + 真实浏览器领域验收仍
  UNVERIFIED。

## 3. 校验

```text
python3 scripts/check-layout.py
python3 scripts/check-layout.py --checkouts
```

根平台 CI（本 PR eco lane）的结果以 PR 记录为准；本地检查在提交前执行。
