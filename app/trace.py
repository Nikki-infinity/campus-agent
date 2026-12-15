"""调用链日志：每次工具调用写一行 JSONL，可按 session 查。

字段（对应任务书「每一步：意图、工具、参数、结果、耗时」）：
  time / session_id / turn / tool / args / result / elapsed_ms / attempts / success
"""

import json
from datetime import datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
TRACE_FILE = ROOT / "data" / "traces.jsonl"


def log(entry: dict) -> None:
    entry = {"time": datetime.now().strftime("%Y-%m-%d %H:%M:%S"), **entry}
    with TRACE_FILE.open("a", encoding="utf-8") as f:
        f.write(json.dumps(entry, ensure_ascii=False) + "\n")


def read_session(session_id: str) -> list[dict]:
    if not TRACE_FILE.exists():
        return []
    rows = []
    with TRACE_FILE.open(encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if line:
                row = json.loads(line)
                if row.get("session_id") == session_id:
                    rows.append(row)
    return rows
