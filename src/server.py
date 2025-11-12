import os
import httpx

from starlette.applications import Starlette
from starlette.middleware.base import BaseHTTPMiddleware
from starlette.responses import JSONResponse
from starlette.routing import Mount

from mcp.server.fastmcp import FastMCP
from mcp.server.fastmcp import Context
from mcp import tool


# ============
# Config via env
# ============
ROWBOAT_HOST = os.environ.get("ROWBOAT_HOST", "http://rowboat:3000")
ROWBOAT_PROJECT_ID = os.environ["ROWBOAT_PROJECT_ID"]
ROWBOAT_API_KEY = os.environ["ROWBOAT_API_KEY"]

AUTH_TOKEN = os.environ.get("AUTH_TOKEN")  # token pour OpenWebUI (Bearer)


# ============
# MCP server
# ============
mcp = FastMCP("rowboat-mcp-http")


@tool()  # déclare un tool MCP
async def rowboat_chat(
    message: str,
    workflow_id: str | None = None,
    state: dict | None = None,
    ctx: Context | None = None,
) -> str:
    """
    Envoie un message à Rowboat et retourne la dernière réponse.
    """

    url = f"{ROWBOAT_HOST}/api/v1/{ROWBOAT_PROJECT_ID}/chat"

    payload = {
        "messages": [
            {
                "role": "user",
                "content": message,
            }
        ],
        "state": state,
        "workflowId": workflow_id,
    }

    headers = {
        "Authorization": f"Bearer {ROWBOAT_API_KEY}",
        "Content-Type": "application/json",
    }

    async with httpx.AsyncClient(timeout=60) as client:
        resp = await client.post(url, json=payload, headers=headers)
        resp.raise_for_status()
        data = resp.json()

    # Rowboat renvoie une liste de messages + un state que tu peux réutiliser 
    messages = data.get("messages", [])
    last = messages[-1]["content"] if messages else ""

    # Tu peux aussi stocker le state dans ctx.metadata si besoin
    if ctx is not None:
        ctx.metadata["rowboat_state"] = data.get("state")

    return last


# ============
# Auth middleware (Bearer)
# ============
class BearerAuthMiddleware(BaseHTTPMiddleware):
    async def dispatch(self, request, call_next):
        if AUTH_TOKEN:
            auth = request.headers.get("authorization", "")
            if auth != f"Bearer {AUTH_TOKEN}":
                return JSONResponse(
                    {"detail": "Unauthorized"}, status_code=401
                )
        return await call_next(request)


# ============
# ASGI app exposant MCP HTTP streamable
# ============
def build_app() -> Starlette:
    # streamable_http_app() crée les endpoints MCP HTTP/WS. :contentReference[oaicite:6]{index=6}
    mcp_app = mcp.streamable_http_app()

    app = Starlette(
        routes=[
            # on monte le MCP server à la racine "/"
            Mount("/", app=mcp_app),
        ]
    )
    app.add_middleware(BearerAuthMiddleware)
    return app


app = build_app()


def main():
    import uvicorn

    uvicorn.run(
        "src.server:app",
        host="0.0.0.0",
        port=int(os.environ.get("PORT", "8000")),
    )
