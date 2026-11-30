# 扩展组件候选固定（2026-11-30）

本轮把两个已完成组件级开发的扩展仓提交固定到主仓库 gitlink。二者 catalog 仍为
`planned`、未登记 `entry`，因此**不计完成率、不进入 base 发行、不被根集成计划
当作 active**；本记录只证明根固定了真实开发候选，不冒充激活或发布。

## 1. 固定表

| 组件 | 路径 | 旧 gitlink | 新 gitlink | 组件证据 |
|---|---|---|---|---|
| ext-http | `extensions/http` | `a42db22…` | `8fe0bee24c92a5a71747b67fa4f9265993c110b7` | PR #14 合并；#13 字节预算修复（固定 8 MiB → 最小页数、单次头部编码、8 次 6 头请求回归）；组件测试 PASS；仓库 CI push #24 success |
| ext-ai | `extensions/ai` | `4d2c3e4…` | `3e010129ff87619b8389cd6f8c0eab890d0bbf47` | PR #6 合并；HTTP 重 pin 到 `8fe0bee`；39 fixture cases PASS；真实模型 smoke PASS（deepseek-flash/finish=stop）；组件 CI push #8 / PR #9 success |

## 2. 未激活/未发布事实

- `extensions/http`、`extensions/ai` 在根 catalog 仍 `state = "planned"`，没有
  `entry`，不进入默认 Bundle/发行组合。
- `ext-ai` 仍保留严格 JSON 词法临时守卫：官方 Bundle 0.3.0 已提供
  `json.严格解析`，但组件 CI 镜像仍发布 Bundle 0.2.0；切换保留为后续独立 PR，
  不伪造为 CI 已验证。
- `ext-http#3`（真实 loopback 多请求）与 ext-ai AI-U1（CLI #24）仍 UNVERIFIED。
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
