"""多轮 + 追问 的演示。

看两件事：
1. 信息不全时，模型会不会反问而不是瞎调工具
2. 用户补充后，模型能不能结合上文正确调工具
"""

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from app import agent


def say(session_id: str, question: str) -> None:
    result = agent.run(session_id, question)
    print("用户:", question)
    print("助手:", result["answer"])
    for step in result["steps"]:
        print("  工具:", step["tool"], step["args"])
    print("-" * 60)


if __name__ == "__main__":
    sid = "demo-multi"
    say(sid, "帮我查一下课表")
    say(sid, "第三周周一")
    say(sid, "那周三呢？")
