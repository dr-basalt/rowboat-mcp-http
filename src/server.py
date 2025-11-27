import os
import json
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


@tool()
async def rowboat_chat(
    message: str,
    workflow_id: str | None = None,
    reset_context: bool = False,
    ctx: Context | None = None,
) -> str:
    """
    Envoie un message à Rowboat en maintenant le contexte complet de la conversation.

    Args:
        message: Le message utilisateur à envoyer
        workflow_id: ID du workflow spécifique (optionnel, utilise le workflow de production par défaut)
        reset_context: Si True, réinitialise l'historique de la conversation
        ctx: Contexte MCP pour la persistence

    Returns:
        La réponse complète de Rowboat, incluant tous les messages des agents
    """

    if ctx is None:
        raise ValueError("Context is required for maintaining conversation state")

    # Récupère l'historique et le state du contexte
    if reset_context:
        conversation_history = []
        rowboat_state = None
    else:
        conversation_history = ctx.metadata.get("rowboat_messages", [])
        rowboat_state = ctx.metadata.get("rowboat_state")

    # Ajoute le nouveau message utilisateur à l'historique
    conversation_history.append({
        "role": "user",
        "content": message,
    })

    url = f"{ROWBOAT_HOST}/api/v1/{ROWBOAT_PROJECT_ID}/chat"

    payload = {
        "messages": conversation_history,
        "state": rowboat_state,
    }

    if workflow_id:
        payload["workflowId"] = workflow_id

    headers = {
        "Authorization": f"Bearer {ROWBOAT_API_KEY}",
        "Content-Type": "application/json",
    }

    # Tente d'abord le streaming (certaines APIs supportent stream: true)
    response_text = ""
    new_messages = []

    try:
        # Essaye avec streaming
        async with httpx.AsyncClient(timeout=120) as client:
            # Tente avec le paramètre stream dans le payload
            stream_payload = {**payload, "stream": True}

            async with client.stream("POST", url, json=stream_payload, headers=headers) as resp:
                if resp.status_code == 200:
                    # Le streaming fonctionne !
                    async for line in resp.aiter_lines():
                        if line.strip():
                            # Parse les événements SSE ou les chunks JSON
                            if line.startswith("data: "):
                                data_str = line[6:]
                                if data_str.strip() == "[DONE]":
                                    break
                                try:
                                    chunk = json.loads(data_str)
                                    # Accumule les messages
                                    if "messages" in chunk:
                                        new_messages.extend(chunk.get("messages", []))
                                    if "content" in chunk:
                                        response_text += chunk["content"]
                                except json.JSONDecodeError:
                                    continue
                            else:
                                # Peut-être du JSON en ligne
                                try:
                                    chunk = json.loads(line)
                                    if "messages" in chunk:
                                        new_messages.extend(chunk.get("messages", []))
                                        rowboat_state = chunk.get("state", rowboat_state)
                                    if "content" in chunk:
                                        response_text += chunk["content"]
                                except json.JSONDecodeError:
                                    continue
                else:
                    raise httpx.HTTPStatusError(
                        f"Status {resp.status_code}",
                        request=resp.request,
                        response=resp
                    )

    except (httpx.HTTPStatusError, httpx.StreamError):
        # Le streaming n'est pas supporté, fait un appel standard
        async with httpx.AsyncClient(timeout=120) as client:
            resp = await client.post(url, json=payload, headers=headers)
            resp.raise_for_status()
            data = resp.json()

            new_messages = data.get("messages", [])
            rowboat_state = data.get("state")

    # Si on n'a pas récupéré de messages via streaming, utilise new_messages
    if not response_text and new_messages:
        # Construit la réponse en incluant tous les messages
        response_parts = []
        for msg in new_messages:
            agent_type = msg.get("agenticResponseType", "external")
            sender = msg.get("agenticSender")
            content = msg.get("content", "")

            # Affiche les messages internes des agents pour voir le flow
            if agent_type == "internal" and sender:
                response_parts.append(f"[Agent: {sender}] {content}")
            else:
                response_parts.append(content)

        response_text = "\n\n".join(response_parts)

    # Met à jour l'historique avec les nouveaux messages
    conversation_history.extend(new_messages)

    # Sauvegarde dans le contexte pour le prochain appel
    ctx.metadata["rowboat_messages"] = conversation_history
    ctx.metadata["rowboat_state"] = rowboat_state

    return response_text or "Aucune réponse de Rowboat"


@tool()
async def get_conversation_state(ctx: Context | None = None) -> str:
    """
    Affiche l'état actuel de la conversation avec Rowboat.

    Returns:
        Un résumé de l'historique et du state actuel
    """
    if ctx is None:
        return "Context non disponible"

    messages = ctx.metadata.get("rowboat_messages", [])
    state = ctx.metadata.get("rowboat_state")

    if not messages:
        return "Aucune conversation en cours"

    summary = f"📊 Conversation State\n\n"
    summary += f"Total messages: {len(messages)}\n"
    summary += f"State: {json.dumps(state, indent=2) if state else 'null'}\n\n"
    summary += "Recent messages:\n"

    # Affiche les 5 derniers messages
    for msg in messages[-5:]:
        role = msg.get("role", "unknown")
        content = msg.get("content", "")[:100]  # Truncate
        agent_type = msg.get("agenticResponseType")
        sender = msg.get("agenticSender")

        if agent_type:
            summary += f"  [{role}] ({agent_type}"
            if sender:
                summary += f" from {sender}"
            summary += f"): {content}...\n"
        else:
            summary += f"  [{role}]: {content}...\n"

    return summary


@tool()
async def reset_conversation(ctx: Context | None = None) -> str:
    """
    Réinitialise complètement l'historique de conversation avec Rowboat.

    Returns:
        Message de confirmation
    """
    if ctx is None:
        return "Context non disponible"

    ctx.metadata["rowboat_messages"] = []
    ctx.metadata["rowboat_state"] = None

    return "✅ Conversation réinitialisée. Le prochain message démarrera une nouvelle conversation."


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
