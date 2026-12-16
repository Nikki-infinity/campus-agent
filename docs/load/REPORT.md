# 压测报告 · campus-agent

> 日期：2026-12-16 · 工具：k6 v2.4.0 · 对象：本机 uvicorn（未压 Back4App 免费实例）

## 1. 环境

| 项 | 值 |
|---|---|
| 机器 | AMD Ryzen 7 8845HS（8 核 16 线程）· 31.3 GB 内存 · Windows 11 家庭版 |
| 服务 | `uvicorn app.main:app --port 8001`，**单进程单 worker**，本机环回 |
| 运行环境 | Python 3.13.13 · FastAPI 0.168.1 · uvicorn 0.57.0 · openai 3.69.1 |
| 模型（真实轮） | `deepseek-chat`（Function Calling，5 个工具） |
| 压测脚本 | `tests/load/agent_chat.js` |

## 2. 场景设计

- 端点：`POST /api/agent/chat`（`message` + `session_id`）。
- **20 VU × 5 轮 = 100 请求**；每个 VU 固定 `session_id=load-<vu>`，5 轮用 5 个不同问题
  （查课表 / 找空教室 / 报修 / 失物招领 / 查天气）。
- **mock 模式**（服务端 `LLM_MOCK=1`）：不调 DeepSeek、不调工具，直接返回固定文案；
  但仍会读写 `data/sessions.json`（有锁 + 原子写），所以**会话文件持久化在压测范围内**。
- **真实 LLM 小样本**：同一场景、服务端关闭 mock（每请求 1–2 次 DeepSeek 调用，含工具调用）。

复现命令：

```powershell
# 服务端：mock
$env:LLM_MOCK="1"; .\.venv\Scripts\python.exe -m uvicorn app.main:app --port 8001

# mock
k6 run -e VUS=20 -e ITERATIONS=5 --summary-export docs\load\agent_20vu_mock.json tests\load\agent_chat.js

# 真实 LLM 小样本（服务端不设 LLM_MOCK）
k6 run -e VUS=20 -e ITERATIONS=5 --summary-export docs\load\agent_20vu_real_llm.json tests\load\agent_chat.js
```

## 3. 结果

### 3.1 mock（本地服务自身能力）

| 场景 | 请求数 | QPS | 平均 | P95 | P99 | 错误率 | 429 |
|---|---|---|---|---|---|---|---|
| 20 VU × 5 轮 | 100 | **62.4** | 275.0ms | **474.2ms** | 628.6ms | 0% | 0 |

### 3.2 真实 LLM 小样本（端到端）

| 场景 | 请求数 | QPS | 平均 | P95 | P99 | 错误率 | 429 |
|---|---|---|---|---|---|---|---|
| 20 VU × 5 轮 | 100 | 21.5 | 697.7ms | **1711.0ms** | 2289.3ms | 0% | 0 |

### 3.3 token 成本（真实 LLM 小样本）

| 指标 | 值 |
|---|---|
| prompt tokens | 134,007 |
| completion tokens | 1,800 |
| total tokens | 135,807（约 **1,358 / 请求**） |

按 DeepSeek 官网 2026-12 价目（`deepseek-flash`）：**非高峰**输入 $0.15 / 输出 $0.60 每 1M tokens（高峰为 2 倍）。
本次运行时间为北京时间下午（UTC 05:5x，非高峰）。

| 项目 | 100 次请求成本 | 单次成本 |
|---|---|---|
| Agent | ≈ **$0.021**（约 ¥0.15） | ≈ $0.00021 |

> 模型别名 `deepseek-chat` 按 flash 档估算；单价以官网为准。

## 4. 结论

1. **mock 模式下 20 并发 × 5 轮：100 个请求全部成功、0 错误、0 个 429**；mock QPS 62.4、P95 474ms。
   mock 请求仍然要读写 `sessions.json`（锁 + 原子写），所以这组数字也包含了并发会话落盘的成本。
2. 真实 LLM 下平均 698ms / P95 1.71s，QPS 21.5；每请求 prompt ~1,340 tokens（工具 schema + 对话上下文占大头）。
3. 本次小样本没有出现 429、没有失败；但样本只有 100 次，**不能证明大规模下无限流**。
4. mock 与真实的差距说明：Agent 的耗时主要是模型调用，而不是本地 HTTP/工具逻辑。

## 5. 局限（必须说明）

- 本机环回、**单 uvicorn worker**、Windows；不是生产环境，也未压 Back4App 免费实例。
- mock 会跳过工具调用和 DeepSeek；**工具执行链路（含重试）不在本次压测范围内**。
- 样本小（100 请求，mock 轮只跑了约 1.6s），QPS 对测试时长敏感。
- 未测并发写冲突的极端情况（如 100 VU 长时间压）；`sessions.json` 是单文件存储，不适合高并发写。
- token 成本为按官方价目估算，未含网络与代理成本。

## 6. 可以继续做的改进

1. 加多 worker / 用数据库替换 `sessions.json` 后再压并发。
2. 真实 LLM 做更长稳态测试（如 5 VU × 3min），观察限流与重试。
3. 压测里加入 `/api/agent/tools`、`/api/agent/logs/{session_id}` 的读取场景。
4. 把会话落盘改成 SQLite（WAL）并对比并发吞吐。
