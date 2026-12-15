"""项目二评测：跑 eval/tasks.jsonl（20 条任务），输出 4 个指标。

用法：
    .\\.venv\\Scripts\\python.exe scripts\\eval.py
"""

import json
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from app import agent

TASKS_FILE = ROOT / "eval" / "tasks.jsonl"
RESULT_FILE = ROOT / "eval" / "results.jsonl"
REPORT_FILE = ROOT / "eval" / "report.md"


def main() -> None:
    tasks = [json.loads(l) for l in TASKS_FILE.open(encoding="utf-8") if l.strip()]
    run_id = str(int(time.time()))

    results = []
    for i, task in enumerate(tasks, 1):
        sid = f"eval-{run_id}-{task['id']}"
        answers, steps, rounds, tokens = [], [], 0, 0

        for msg in task["turns"]:
            r = agent.run(sid, msg)
            answers.append(r["answer"])
            steps += r["steps"]
            rounds += r["rounds"]
            tokens += r["tokens"]

        final = answers[-1] if answers else ""
        called = [s["tool"] for s in steps]

        if task["expected_tool"] is None:
            tool_ok = len(called) == 0
        else:
            tool_ok = task["expected_tool"] in called

        if task["keywords"]:
            completed = any(k in final for k in task["keywords"])
        else:
            completed = bool(final.strip()) and tool_ok

        failed = any(not s["success"] for s in steps)

        results.append({
            "id": task["id"],
            "turns": task["turns"],
            "expected_tool": task["expected_tool"],
            "called_tools": called,
            "tool_ok": tool_ok,
            "completed": completed,
            "answer": final,
            "rounds": rounds,
            "tokens": tokens,
            "had_tool_failure": failed,
        })
        print(f"[{i}/20] {task['id']} tool_ok={tool_ok} completed={completed} called={called}")

    with RESULT_FILE.open("w", encoding="utf-8") as f:
        for r in results:
            f.write(json.dumps(r, ensure_ascii=False) + "\n")

    n = len(results)
    completed_n = sum(1 for r in results if r["completed"])
    tool_n = sum(1 for r in results if r["tool_ok"])

    # 平均轮数：完成任务需要的用户消息条数
    done = [r for r in results if r["completed"]]
    avg_turns = sum(len(r["turns"]) for r in done) / len(done) if done else 0

    # 失败恢复率：出现过工具失败的任务里，最终完成的比例
    failed_tasks = [r for r in results if r["had_tool_failure"]]
    recovery = (sum(1 for r in failed_tasks if r["completed"]) / len(failed_tasks)) if failed_tasks else 0

    report = f"""# 评测报告（项目二 · Campus Agent）

评测集：eval/tasks.jsonl（{n} 条任务，含多轮） · run_id={run_id}

| 指标 | 本系统 | 任务书目标 |
|---|---|---|
| 任务完成率 | {completed_n}/{n} = {completed_n / n:.1%} | ≥ 80% |
| 工具选择准确率 | {tool_n}/{n} = {tool_n / n:.1%} | ≥ 90% |
| 平均轮数 | {avg_turns:.2f} 轮（按已完成任务的用户消息数） | ≤ 3 轮 |
| 失败恢复率 | {len([r for r in failed_tasks if r['completed']])}/{len(failed_tasks)} = {recovery:.1%} | ≥ 70% |

- 出现工具失败的任务数：{len(failed_tasks)}
- 平均 token（每条任务）：{sum(r['tokens'] for r in results) / n:.0f}
- 明細见 eval/results.jsonl
"""
    REPORT_FILE.write_text(report, encoding="utf-8")
    print("\n" + report)


if __name__ == "__main__":
    main()
