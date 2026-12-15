"""手动验收 5 个工具：不经过大模型，直接调用。"""

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from app import tools


def main() -> None:
    print("1) query_schedule(3, '周一')")
    print(tools.query_schedule(3, "周一"))

    print("\n2) find_empty_room('三教', '周三', 1, 2)  # 301 被占用")
    print(tools.find_empty_room("三教", "周三", 1, 2))

    print("\n3) report_repair('三教 201', '灯不亮')")
    print(tools.report_repair("三教 201", "灯不亮"))

    print("\n4) lost_and_found('校园卡')")
    print(tools.lost_and_found("校园卡"))

    print("\n5) lost_and_found(kind='招领')")
    print(tools.lost_and_found(kind="招领"))

    print("\n6) get_weather('桂林')")
    print(tools.get_weather("桂林"))

    print("\n7) 错误参数：find_empty_room('五教', '周一', 1, 2)")
    print(tools.find_empty_room("五教", "周一", 1, 2))


if __name__ == "__main__":
    main()
