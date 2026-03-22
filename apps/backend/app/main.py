from ag_ui_langgraph import add_langgraph_fastapi_endpoint
from copilotkit import LangGraphAGUIAgent
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.agent.graph import build_graph
from app.api.routes import chat, health, threads
from app.config import settings

app = FastAPI(
    title="Codebase Agent API",
    version="0.1.0",
)

origins = [origin.strip() for origin in settings.cors_allow_origins.split(",") if origin.strip()]

app.add_middleware(
    CORSMiddleware,
    allow_origins=origins or ["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(health.router, tags=["health"])
app.include_router(chat.router, prefix="/api/chat", tags=["chat"])
app.include_router(threads.router, prefix="/api/threads", tags=["threads"])

# Build the agent graph once at startup
agent_graph = build_graph()

# Expose the agent via the AG-UI protocol for CopilotKit
add_langgraph_fastapi_endpoint(
    app=app,
    agent=LangGraphAGUIAgent(
        name="codebase_agent",
        description="An AI agent that investigates codebases to answer questions with grounded evidence.",  # noqa: E501
        graph=agent_graph,
    ),
    path="/api/copilotkit",
)
