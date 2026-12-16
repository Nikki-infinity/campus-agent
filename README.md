# campus-agent

**校园办事 Agent**：用自然语言完成校园里的多步任务——查课表、找空教室、报修、查失物招领、查天气。

模型负责**意图识别与参数抽取**，代码负责**执行工具**；每一步工具调用都有日志可查。

> 这是与 [campus-rag](../campus-rag) 并列的第二个 AI 项目：
> - **campus-rag** 是 RAG（基于资料回答，能"说"）
> - **campus-agent** 是 Agent（调用工具办事，能"做"）

---

## 架构

```
用户："帮我在三教找个周三 1-2 节的空教室"
        │
        ▼
   DeepSeek + 5 个工具的 JSON Schema（app/schemas.py）
        │  ← 模型决定：调 find_empty_room
        ▼
   agent 循环（app/agent.py）
        ├── 参数不全 → 反问问用户 ──┐
        ├── 执行工具（app/tools.py）│
        ├── 失败自动重试（最多 2 次）│
        └── 结果回喂模型 ←────────┘
        │
        ▼
   汇总回答 + 调用链日志（data/traces.jsonl）
```

## 5 个工具

| 工具 | 入参 | 返回 | 数据来源 |
|---|---|---|---|
| `query_schedule` | `week`(1-20), `weekday` | 课程列表 | `data/schedule.json` |
| `find_empty_room` | `building`, `weekday`, `start`, `end`, `start`/`end` 为节次 | 空闲教室列表 | `data/rooms.json` |
| `report_repair` | `location`, `description` | 工单号 + 状态 | `data/repairs.json` |
| `lost_and_found` | `keyword`(可选), `kind`(失物/招领，可选) | 物品列表 | `data/lostfound.json` |
| `get_weather` | `city`, `date`(可选；支持"今天/明天/后天"或 YYYY-MM-DD) | 当前天气 + 未来 3 天预报 | wttr.in 公开 API（免 key） |

## 接口

| 方法 | 路径 | 入参 | 返回 |
|---|---|---|---|
| GET | `/` | — | 网页聊天界面 |
| GET | `/api/health` | — | `{status, service, version}` |
| GET | `/api/agent/tools` | — | 5 个工具的 name / description / parameters |
| POST | `/api/agent/chat` | `{message, session_id}` | `{session_id, answer, steps, tokens, rounds}` |
| GET | `/api/agent/logs/{session_id}` | session_id | `{count, items}`：该会话的全部调用链 |

**`steps` 每一项**：`{tool, args, result, elapsed_ms, attempts, success}`

## 评测结果

自建 **20 条任务测试集**（`eval/tasks.jsonl`，含多轮与失败恢复场景），详见 `eval/report.md`。

| 指标 | 本系统 | 任务书目标 |
|---|---|---|
| 任务完成率 | 20/20 = **100%** | ≥ 80% |
| 工具选择准确率 | 20/20 = **100%** | ≥ 90% |
| 平均轮数 | **1.25** 轮 | ≤ 3 轮 |
| 失败恢复率 | 1/1 = 100% | ≥ 70% |

> ⚠️ **评测口径说明**：评测集为自建、偏容易；判分基于关键词包含（不是人工或模型判分）；
> 失败恢复场景只有 1 条样本。结果仅供参考，不代表通用能力。

## 压测（k6）

脚本：`tests/load/agent_chat.js`（`/api/agent/chat`，20 VU × 5 轮，每个 VU 固定 `session_id`）。
完整报告与原始 JSON：**[docs/load/REPORT.md](docs/load/REPORT.md)**、`docs/load/*.json`。

| 场景 | 请求数 | QPS | P95 | P99 | 失败 | 429 |
|---|---|---|---|---|---|---|
| mock 20 VU × 5 轮 | 100 | 62.4 | 474.2ms | 628.6ms | 0 | 0 |
| 真实 LLM 20 VU × 5 轮 | 100 | 21.5 | 1711.0ms | 2289.3ms | 0 | 0 |

- mock：`LLM_MOCK=1`（不调 DeepSeek、不调工具；仍读写 `sessions.json`，有锁 + 原子写）
- 真实 LLM 小样本：prompt 134,007 + completion 1,800 tokens，按官网价估算 ≈ $0.021
- 环境：本机单 worker uvicorn（Ryzen 7 8845HS / 31GB / Win11），**未压 Back4App 免费实例**
- **局限**：单机单 worker、mock 跳过工具调用、样本仅 100 请求

## 快速开始

```powershell
# 1. 环境
py -3.13 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt

# 2. 密钥：复制 .env.example 为 .env，填写 DEEPSEEK_API_KEY

# 3. 启动（端口 8001，避开项目一的 8000）
.\start-dev.bat
```

- 网页界面：<http://127.0.0.1:8001/>
- 接口文档：<http://127.0.0.1:8001/docs>

## 目录结构

```
campus-agent/
├── app/
│   ├── main.py        FastAPI：网页 + 4 个接口
│   ├── agent.py       agent 循环（多轮 / 重试 / trace）
│   ├── tools.py       5 个工具函数
│   ├── schemas.py     工具的 Function Calling Schema
│   ├── trace.py       调用链日志（JSONL）
│   ├── store.py       数据读写
│   └── static/index.html  网页聊天界面
├── data/
│   ├── schedule.json / rooms.json / lostfound.json / repairs.json  工具数据
│   ├── sessions.json  会话历史
│   └── traces.jsonl   调用链日志
├── eval/
│   ├── tasks.jsonl    20 条任务测试集
│   ├── results.jsonl  逐条结果
│   └── report.md      指标报告
└── scripts/
    ├── test_tools.py          工具单测
    ├── try_function_call.py   Function Calling 演示
    ├── try_multi_turn.py      多轮 + 追问
    ├── try_retry.py           重试 + 日志
    └── eval.py                20 条评测
```

## 已知限制

- 天气数据来自 wttr.in 公开 API（免 key），网络不通时返回 error；天气描述做了常见中英对照
- **重试不区分错误类型**：参数错（如"五教不存在"）也会重试 2 次，属于确定性错误，本不该重试
- 会话历史只存问答文本，**不保留上一轮工具结果**；跨轮引用详细数据可能不准
- 评测集自建、偏容易，判分用关键词
- 数据是 JSON 文件而非数据库；单进程可跑，不适合并发写

## 进度

- [x] 5 个工具 + Function Calling
- [x] 多轮对话 + 参数缺失追问
- [x] 失败重试 + 调用链日志
- [x] FastAPI 3 接口 + 网页界面
- [x] 20 条评测 + 4 指标
- [x] 接真实天气 API（wttr.in）
- [ ] 接入微信小程序（复用项目三的界面）
