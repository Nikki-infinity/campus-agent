"""Campus Agent API：3 个接口（chat / tools / logs）+ health。"""

import logging
from pathlib import Path

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from pydantic import BaseModel, Field

from app import agent, trace
from app.schemas import TOOLS

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(levelname)s | %(message)s",
)
logger = logging.getLogger("campus_agent")

app = FastAPI(title="Campus Agent API", version="0.1.0")

# 允许 H5（另一个域名）跨域调用。
# 演示项目无鉴权，直接放开；正式项目要按域名白名单配置。
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

STATIC_DIR = Path(__file__).resolve().parent / "static"


@app.get("/", include_in_schema=False)
def index() -> FileResponse:
    """网页聊天界面。"""
    return FileResponse(STATIC_DIR / "index.html")


class ChatRequest(BaseModel):
    message: str = Field(..., min_length=1, max_length=500, description="用户的话")
    session_id: str = Field("default", min_length=1, max_length=64, description="会话 id")


@app.get("/api/health")
def health() -> dict:
    return {"status": "ok", "service": "campus-agent", "version": "0.1.0"}


@app.get("/api/agent/tools")
def list_tools() -> dict:
    """工具清单与 schema，方便调试。"""
    return {
        "count": len(TOOLS),
        "tools": [
            {
                "name": t["function"]["name"],
                "description": t["function"]["description"],
                "parameters": t["function"]["parameters"],
            }
            for t in TOOLS
        ],
    }


@app.post("/api/agent/chat")
def chat(req: ChatRequest) -> dict:
    logger.info("收到消息: session=%s msg=%s", req.session_id, req.message)
    try:
        result = agent.run(req.session_id, req.message)
    except Exception:
        logger.exception("Agent 处理失败")
        raise HTTPException(status_code=503, detail="Agent 服务暂时不可用")

    logger.info(
        "回答完成: session=%s rounds=%s steps=%s tokens=%s",
        req.session_id, result["rounds"], len(result["steps"]), result["tokens"],
    )
    return {"session_id": req.session_id, **result}


@app.get("/api/agent/logs/{session_id}")
def get_logs(session_id: str) -> dict:
    rows = trace.read_session(session_id)
    return {"session_id": session_id, "count": len(rows), "items": rows}
