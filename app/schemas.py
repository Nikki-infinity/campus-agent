"""5 个工具的 Function Calling 描述（OpenAI 格式）。

description 是写给模型看的——
写清楚"什么时候该调这个工具"，比写清楚"参数类型"更重要。
"""

TOOLS = [
    {
        "type": "function",
        "function": {
            "name": "query_schedule",
            "description": "查询指定教学周、星期几的课程安排。用户问'第X周周几有什么课'时调用。",
            "parameters": {
                "type": "object",
                "properties": {
                    "week": {"type": "integer", "description": "教学周，1-20"},
                    "weekday": {
                        "type": "string",
                        "enum": ["周一", "周二", "周三", "周四", "周五", "周六", "周日"],
                        "description": "星期几",
                    },
                },
                "required": ["week", "weekday"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "find_empty_room",
            "description": "在指定教学楼查找某天某节次区间内空闲的教室。用户要自习、找空教室时调用。",
            "parameters": {
                "type": "object",
                "properties": {
                    "building": {"type": "string", "description": "教学楼名称，如 三教、四教"},
                    "weekday": {
                        "type": "string",
                        "enum": ["周一", "周二", "周三", "周四", "周五", "周六", "周日"],
                        "description": "星期几",
                    },
                    "start": {"type": "integer", "description": "开始节次，1-12"},
                    "end": {"type": "integer", "description": "结束节次，1-12"},
                },
                "required": ["building", "weekday", "start", "end"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "report_repair",
            "description": "提交校园设施报修工单。用户说某处坏了、需要维修时调用。",
            "parameters": {
                "type": "object",
                "properties": {
                    "location": {"type": "string", "description": "报修地点，如 三教 201"},
                    "description": {"type": "string", "description": "故障描述"},
                },
                "required": ["location", "description"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "lost_and_found",
            "description": "查询失物招领信息。用户找丢失的物品、或问有没有人捡到时调用。",
            "parameters": {
                "type": "object",
                "properties": {
                    "keyword": {"type": "string", "description": "物品名或地点关键词，可不填"},
                    "kind": {
                        "type": "string",
                        "enum": ["失物", "招领"],
                        "description": "失物=登记的丢失物品；招领=捡到的物品。可不填",
                    },
                },
                "required": [],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "get_weather",
            "description": "查询城市天气。用户问天气时调用。",
            "parameters": {
                "type": "object",
                "properties": {
                    "city": {"type": "string", "description": "城市名"},
                    "date": {"type": "string", "description": "日期，如 2026-12-16，可不填"},
                },
                "required": ["city"],
            },
        },
    },
]
