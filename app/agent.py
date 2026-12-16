"""Agent 循环：多轮对话 + 工具调用 + 失败重试 + 调用链日志。"""

import json
import os
import threading
import time

from dotenv import load_dotenv
from openai import OpenAI

from app import trace, tools
from app.schemas import TOOLS
from app.store import load, save

load_dotenv()

# 压测用 mock 开关（默认关闭，生产行为不变）
MOCK_LLM = os.getenv("LLM_MOCK", "0") == "1"
MOCK_ANSWER = "这是压测模拟回答：已收到你的请求（LLM_MOCK=1）。"

client = OpenAI(
    api_key=os.getenv("DEEPSEEK_API_KEY", "").strip(),
    base_url="https://api.deepseek.com",
)

FUNCS = {
    "query_schedule": tools.query_schedule,
    "find_empty_room": tools.find_empty_room,
    "report_repair": tools.report_repair,
    "lost_and_found": tools.lost_and_found,
    "get_weather": tools.get_weather,
}

SESSIONS_FILE = "sessions.json"
MAX_ROUNDS = 6
MAX_TOOL_RETRY = 2  # 工具失败后最多再试 2 次
_LOCK = threading.RLock()  # 并发请求读写同一个 sessions.json 时防写坏


def _sessions() -> dict:
    with _LOCK:
        try:
            return load(SESSIONS_FILE).get("sessions", {})
        except FileNotFoundError:
            return {}


def _save_sessions(sessions: dict) -> None:
    with _LOCK:
        save(SESSIONS_FILE, {"sessions": sessions})


def _call_tool(name: str, args: dict) -> tuple[dict, int]:
    """执行工具。返回 error 或抛异常时自动重试，最多 MAX_TOOL_RETRY 次。"""
    func = FUNCS.get(name)
    if func is None:
        return {"error": f"未知工具：{name}"}, 1

    result: dict = {}
    attempts = 0
    for attempts in range(1, MAX_TOOL_RETRY + 2):
        try:
            result = func(**args)
        except TypeError as e:
            result = {"error": f"参数不对：{e}"}
        except Exception as e:
            result = {"error": f"工具执行失败：{e}"}

        if not (isinstance(result, dict) and "error" in result):
            break

    return result, attempts


def run(session_id: str, question: str) -> dict:
    sessions = _sessions()
    history = sessions.get(session_id, [])
    turn = len(history) // 2 + 1

    if MOCK_LLM:
        with _LOCK:
            sessions = _sessions()
            history = sessions.get(session_id, [])
            history = history + [
                {"role": "user", "content": question},
                {"role": "assistant", "content": MOCK_ANSWER},
            ]
            sessions[session_id] = history
            _save_sessions(sessions)
        return {
            "answer": MOCK_ANSWER,
            "steps": [],
            "tokens": 0,
            "prompt_tokens": 0,
            "completion_tokens": 0,
            "rounds": 1,
        }

    messages = list(history) + [{"role": "user", "content": question}]

    steps: list[dict] = []
    tokens = 0
    prompt_tokens = 0
    completion_tokens = 0
    answer = ""
    rounds = 0

    for rounds in range(1, MAX_ROUNDS + 1):
        resp = client.chat.completions.create(
            model="deepseek-chat",
            messages=messages,
            tools=TOOLS,
            temperature=0,
        )
        tokens += resp.usage.total_tokens if resp.usage else 0
        prompt_tokens += resp.usage.prompt_tokens if resp.usage else 0
        completion_tokens += resp.usage.completion_tokens if resp.usage else 0
        msg = resp.choices[0].message

        if not msg.tool_calls:
            answer = msg.content or ""
            break

        messages.append(msg)

        for call in msg.tool_calls:
            name = call.function.name
            try:
                args = json.loads(call.function.arguments)
            except json.JSONDecodeError:
                args = {}

            started = time.perf_counter()
            result, attempts = _call_tool(name, args)
            elapsed_ms = round((time.perf_counter() - started) * 1000, 1)
            ok = not (isinstance(result, dict) and "error" in result)

            steps.append({
                "tool": name,
                "args": args,
                "result": result,
                "elapsed_ms": elapsed_ms,
                "attempts": attempts,
                "success": ok,
            })

            trace.log({
                "type": "tool",
                "session_id": session_id,
                "turn": turn,
                "tool": name,
                "args": args,
                "result": result,
                "elapsed_ms": elapsed_ms,
                "attempts": attempts,
                "success": ok,
            })

            messages.append({
                "role": "tool",
                "tool_call_id": call.id,
                "content": json.dumps(result, ensure_ascii=False),
            })
    else:
        answer = "抱歉，这个问题我暂时查不到，可以换个说法再试。"

    history = history + [
        {"role": "user", "content": question},
        {"role": "assistant", "content": answer},
    ]
    sessions[session_id] = history
    _save_sessions(sessions)

    trace.log({
        "type": "answer",
        "session_id": session_id,
        "turn": turn,
        "answer": answer,
        "rounds": rounds,
        "tokens": tokens,
    })

    return {
        "answer": answer,
        "steps": steps,
        "tokens": tokens,
        "prompt_tokens": prompt_tokens,
        "completion_tokens": completion_tokens,
        "rounds": rounds,
    }
