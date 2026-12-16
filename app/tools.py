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


WEATHER_ZH = {
    "Sunny": "晴", "Clear": "晴", "Partly Cloudy": "多云", "Partly cloudy": "多云",
    "Cloudy": "多云", "Overcast": "阴", "Mist": "薄雾", "Fog": "雾", "Freezing fog": "冻雾",
    "Smoky haze": "霾", "Haze": "霾", "Patchy rain possible": "局部有雨",
    "Patchy rain nearby": "局部有雨", "Light drizzle": "毛毛雨", "Light rain": "小雨",
    "Light rain shower": "阵雨", "Moderate rain": "中雨", "Heavy rain": "大雨",
    "Light snow": "小雪", "Moderate snow": "中雪", "Heavy snow": "大雪",
    "Thundery outbreaks possible": "可能有雷雨", "Thundery outbreaks in nearby": "附近有雷雨",
}


def _zh(desc: str) -> str:
    return WEATHER_ZH.get(desc, desc)


def get_weather(city: str, date: str = "") -> dict:
    """查天气（数据来自公开 API wttr.in，免 key）。

    date 支持：留空=当前天气；'今天'/'明天'/'后天' 或 'YYYY-MM-DD'。
    """
    import json
    import urllib.parse
    import urllib.request
    from datetime import date as _date, timedelta

    today = _date.today()
    aliases = {"今天": today, "明天": today + timedelta(days=1), "后天": today + timedelta(days=2)}
    target = aliases.get(date)
    if target is None and date:
        try:
            target = _date.fromisoformat(date)
        except ValueError:
            target = None

    url = "https://wttr.in/" + urllib.parse.quote(city) + "?format=j1&lang=zh"
    try:
        req = urllib.request.Request(url, headers={"User-Agent": "campus-agent/1.0"})
        with urllib.request.urlopen(req, timeout=8) as resp:
            data = json.loads(resp.read().decode("utf-8", "ignore"))
    except Exception as e:
        return {"error": f"天气服务暂时不可用：{e}"}

    cur = data["current_condition"][0]
    current = {
        "weather": _zh(cur.get("lang_zh", [{}])[0].get("value", cur["weatherDesc"][0]["value"])),
        "temperature": f"{cur['temp_C']}℃",
        "humidity": f"{cur['humidity']}%",
    }

    forecast = []
    for d in data.get("weather", []):
        noon = d["hourly"][4] if len(d.get("hourly", [])) > 4 else {}
        forecast.append({
            "date": d["date"],
            "weather": _zh(noon.get("lang_zh", [{}])[0].get("value", "")),
            "min": f"{d['mintempC']}℃",
            "max": f"{d['maxtempC']}℃",
        })

    result = {"city": city, "source": "wttr.in", "current": current, "forecast": forecast}

    if target is not None:
        for f in forecast:
            if f["date"] == target.isoformat():
                result.update({"date": f["date"], "weather": f["weather"],
                               "temperature": f"{f['min']}~{f['max']}"})
                return result
        result["note"] = f"预报里没有 {target.isoformat()}（只提供未来 3 天）"

    return result
