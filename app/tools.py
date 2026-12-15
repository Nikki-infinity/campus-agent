"""5 个校园办事工具。

设计原则：
1. 每个函数**独立可运行**，不依赖大模型
2. 参数缺失/非法时返回 {"error": "..."}，而不是直接崩
3. 返回值都是可 JSON 序列化的 dict，方便直接喂给模型
"""

from datetime import datetime

from app.store import load, save


def query_schedule(week: int, weekday: str) -> dict:
    """查某周某天的课表。weekday 用 '周一'…'周日'。"""
    if not 1 <= week <= 20:
        return {"error": "week 应在 1-20 之间"}

    data = load("schedule.json")
    courses = [
        c for c in data["courses"]
        if c["weekday"] == weekday and c["weeks"][0] <= week <= c["weeks"][1]
    ]
    return {"week": week, "weekday": weekday, "count": len(courses), "courses": courses}


def find_empty_room(building: str, weekday: str, start: int, end: int) -> dict:
    """找某教学楼在指定星期、节次区间内没被占用的教室。start/end 是节次整数。"""
    data = load("rooms.json")

    rooms = [r for r in data["rooms"] if r["building"] == building]
    if not rooms:
        return {"error": f"没有找到教学楼：{building}"}

    busy: set[str] = set()
    for b in data["bookings"]:
        if b["weekday"] != weekday:
            continue
        a, c = (int(x) for x in b["sections"].split("-"))
        if a <= end and start <= c:  # 区间有重叠
            busy.add(b["room"])

    free = [
        f"{r['building']} {r['room']}"
        for r in rooms
        if f"{r['building']} {r['room']}" not in busy
    ]
    return {
        "building": building,
        "weekday": weekday,
        "sections": f"{start}-{end}",
        "count": len(free),
        "free_rooms": free,
    }


def report_repair(location: str, description: str) -> dict:
    """提交一条报修工单，返回工单号。"""
    data = load("repairs.json")
    tickets = data.setdefault("tickets", [])

    ticket = {
        "ticket_id": f"R{datetime.now():%Y%m%d}-{len(tickets) + 1:03d}",
        "location": location,
        "description": description,
        "status": "待处理",
        "created_at": datetime.now().strftime("%Y-%m-%d %H:%M"),
    }
    tickets.append(ticket)
    save("repairs.json", data)
    return ticket


def lost_and_found(keyword: str = "", kind: str = "") -> dict:
    """查失物招领。keyword 匹配物品名/地点，kind 为 '失物' 或 '招领'。"""
    items = load("lostfound.json")["items"]
    if keyword:
        items = [i for i in items if keyword in i["name"] or keyword in i["location"]]
    if kind:
        items = [i for i in items if i["type"] == kind]
    return {"count": len(items), "items": items}


def get_weather(city: str, date: str = "") -> dict:
    """查天气（示例数据；真实版本接公开天气 API）。"""
    return {
        "city": city,
        "date": date or datetime.now().strftime("%Y-%m-%d"),
        "weather": "晴",
        "temperature": "12~20℃",
        "note": "示例数据，尚未接入天气 API",
    }
