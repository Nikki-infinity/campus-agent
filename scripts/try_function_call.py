"""第一次 Function Calling：看模型会不会自己选工具、填参数。

用法：
    .\\.venv\\Scripts\\python.exe scripts\\try_function_call.py
    .\\.venv\\Scripts\\python.exe scripts\\try_function_call.py "第三周周一有什么课？"
"""

import json
import os
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from dotenv import load_dotenv
from openai import OpenAI

from app import tools
from app.schemas import TOOLS

load_dotenv()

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


def run(question: str) -> None:
    print("=" * 60)
    print("用户:", question)

    messages = [{"role": "user", "content": question}]

    resp = client.chat.completions.create(
        model="deepseek-chat",
        messages=messages,
        tools=TOOLS,
        temperature=0,
    )
    msg = resp.choices[0].message

    if not msg.tool_calls:
        print("模型没有调用工具，直接回答:", msg.content)
        return

    messages.append(msg)

    for call in msg.tool_calls:
        name = call.function.name
        args = json.loads(call.function.arguments)
        print(f"→ 模型选择工具: {name}")
        print(f"→ 参数: {args}")

        result = FUNCS[name](**args)
        print(f"→ 工具返回: {json.dumps(result, ensure_ascii=False)[:200]}")

        messages.append({
            "role": "tool",
            "tool_call_id": call.id,
            "content": json.dumps(result, ensure_ascii=False),
        })

    final = client.chat.completions.create(
        model="deepseek-chat",
        messages=messages,
        temperature=0,
    )
    print("最终回答:", final.choices[0].message.content)


if __name__ == "__main__":
    qs = sys.argv[1:] or [
        "第三周周一有什么课？",
        "帮我在三教找个周三 1-2 节的空教室",
        "三教201的灯不亮了，帮我报修",
        "我的校园卡丢了，有招领吗？",
        "桂林明天天气怎么样？",
    ]
    for q in qs:
        run(q)
