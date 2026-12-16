"""本地数据读写：所有工具都通过这里取数据，不直接碰文件。"""

import json
from pathlib import Path

DATA_DIR = Path(__file__).resolve().parent.parent / "data"


def load(name: str) -> dict:
    return json.loads((DATA_DIR / name).read_text(encoding="utf-8"))


def save(name: str, obj: dict) -> None:
    """先写临时文件再替换：并发时不会读到写了一半的 JSON。"""
    path = DATA_DIR / name
    tmp = path.with_name(path.name + ".tmp")
    tmp.write_text(json.dumps(obj, ensure_ascii=False, indent=2), encoding="utf-8")
    tmp.replace(path)
