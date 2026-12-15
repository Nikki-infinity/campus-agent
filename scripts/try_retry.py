"""演示重试与调用链日志。

问一个不存在的楼（五教）——工具会返回 error，自动重试 2 次后把错误交给模型。
"""

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from app import agent, trace


def main() -> None:
    sid = "demo-retry"
    result = agent.run(sid, "五教周三 1-2 节有没有空教室？")
    print("助手:", result["answer"])
    print("steps:")
    for s in result["steps"]:
        print("  ", s["tool"], "attempts=", s["attempts"], "success=", s["success"])

    print("\n--- trace（按 session 查）---")
    for row in trace.read_session(sid):
        if row.get("type") == "tool":
            print(row["time"], row["tool"], row["args"], "attempts=", row["attempts"], "success=", row["success"], "elapsed_ms=", row["elapsed_ms"])


if __name__ == "__main__":
    main()
