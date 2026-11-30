# 本地开发凭据（主仓库唯一位置）

本文件说明 Marqdo 本地开发所需的凭据放在哪里、如何加载、如何避免进入任何仓库。**本文件不包含任何凭据值。**

## 1. 唯一位置

本地凭据只放在主仓库根目录的 git 忽略文件中：

| 文件 | 用途 | 忽略规则 |
| --- | --- | --- |
| `.env.local` | 当前工作区的本地开发凭据（推荐，存在时使用） | 根 `.gitignore` 的 `.env.*` |
| `.secrets/dev.env` | 与子仓库约定一致的兼容位置（可选，二选一即可） | 根 `.gitignore` 的 `/.secrets/` |

约束：

- **只有主仓库持有本地开发凭据**；子仓库（git submodule）不保存、不复制、不回显任何凭据。
- 凭据文件权限应为 `600`。
- 任何情况下都不得把凭据提交到 Git、写入 CI YAML、issue、PR、日志、测试报告、证据文件或构建产物。
- CI 使用平台受保护 Secrets，不使用本地凭据文件；规则见 [marqdo#56](https://git.cflmy.cn/cflmy/marqdo/issues/56) §8.2/§8.4。

## 2. 变量清单

`.env.local` 中的变量名（值由维护者提供，不在此记录）：

| 变量 | 用途 |
| --- | --- |
| `MARQDO_GIT_REMOTE` / `MARQDO_GIT_USERNAME` / `MARQDO_GIT_TOKEN` | 自建 Gitea HTTPS 推送与 API |
| `MARQDO_WOODPECKER_URL` / `MARQDO_WOODPECKER_TOKEN` | 自建 Woodpecker CI API |
| `MARQDO_CI_SECRET` | 可选 CI 校验密钥 |
| `MARQDO_LLM_BASE_URL` | 模型服务 OpenAI-compatible 根地址（`https://llm.cflmy.cn/v1`） |
| `MARQDO_LLM_API_KEY` | 模型服务开发密钥（唯一字面值来源） |
| `CFLMY_API_KEY` | `MARQDO_LLM_API_KEY` 的别名；`marqdo-ext-ai` 的 `scripts/real_model_smoke.sh` 默认读取该变量名 |
| `MARQDO_AI_CREDENTIAL_ENV` | 供 AI 扩展真实模型 smoke 使用的凭据变量名（`CFLMY_API_KEY`） |
| `MARQDO_AI_MODEL_ENDPOINT` | 模型服务 `host:port`（`llm.cflmy.cn:443`） |
| `MARQDO_AI_MODEL` | 默认模型 id（`deepseek-flash`） |

模型服务可用模型以 `GET $MARQDO_LLM_BASE_URL/models` 实时结果为准，不要在文档、测试或工单里写死“最新模型表”。

## 3. 加载方式

```sh
set -a; . ./.env.local; set +a
```

只在该 shell 会话内生效；不要 `export` 到全局 shell 配置，也不要把加载命令写进仓库脚本的默认路径。

## 4. 真实模型开发验证

`marqdo-ext-ai` 的真实模型 smoke（需要真实 CLI 与 Bundle 制品，产物由根候选提供）：

```sh
set -a; . ./.env.local; set +a
MARQDO_BIN=<verified marqdo> MARQDO_STDLIB_DIR=<installed Bundle> \
  sh extensions/ai/scripts/real_model_smoke.sh
```

脚本只按 `MARQDO_AI_CREDENTIAL_ENV` 名称读取环境变量，不打印、不落盘凭据；缺少凭据时退出 2 并保持 `UNVERIFIED`。

2026-11-30 的网关可用性探测（**不是**扩展验收）：对 `https://llm.cflmy.cn/v1/chat/completions` 使用 `deepseek-flash` 的真实请求返回 HTTP 200，响应 `model=deepseek-flash`，`finish_reason=stop`。该结果只证明开发凭据与网关可用；AI 扩展的真实验收仍必须按其工单与 [marqdo#56](https://git.cflmy.cn/cflmy/marqdo/issues/56) §8 在真实 CLI/Bundle 组合上执行，结果状态用 `real-api-verified` / `real-api-failed` / `not-run` / `credential-unavailable` / `provider-unavailable` 如实记录。

## 5. 防泄漏检查

提交或推送前在根目录运行：

```sh
python3 scripts/check-dev-secrets.py            # 精确值扫描（默认，必须 PASS）
python3 scripts/check-dev-secrets.py --generic  # 额外提示 key 形状文本（建议）
```

检查内容：

1. 根 `.env.local`、`.secrets/*.env` 等本地凭据文件必须被所在仓库 git 忽略；
2. 从这些文件读取的凭据值不得出现在主仓库或任何已初始化子仓库的 index、tracked worktree、未忽略的 untracked 文件、`.git/config` 或 `.gitmodules` 中；
3. 凭据值不打印；命中时只报告仓库与文件路径，退出码 1。

脚本本地运行，不依赖网络，不把凭据写进参数或临时文件之外的任何位置（临时文件在本次进程内删除）。CI 没有本地凭据文件时该检查为空扫描，因此 CI 的密钥防护靠平台 Secrets 与人工复核，不能把本地检查当成 CI 替代。

## 6. 子仓库要求

- 子仓库不得新增 `.env`/`.secrets` 依赖；子仓库 CI 不持有真实模型密钥、发布私钥或主仓库令牌。
- 子仓库若确实需要外部服务测试，只接收显式传入的 `--allow-env` 变量名或 CI Secrets，并在缺少凭据时如实记 `credential-unavailable` / `UNVERIFIED`。
- 发现任何子仓库出现凭据值：立即轮换该凭据，清除记录，并在该子仓库与主仓库记录事件。

## 7. 轮换

模型服务与 Git/CI 令牌均由维护者控制。若凭据可能已进入某个远端、日志或制品：按 [marqdo#56](https://git.cflmy.cn/cflmy/marqdo/issues/56) §8 的纪律停止使用、轮换、重新登记证据；不得以删除文件的方式假装未泄漏。
