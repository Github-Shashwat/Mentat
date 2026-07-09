from __future__ import annotations

import asyncio
from typing import Annotated
from uuid import uuid4

from fastapi import (
    APIRouter,
    Depends,
    HTTPException,
    Response,
    WebSocket,
    WebSocketDisconnect,
    status,
)

from backend.core.container import get_llm_manager, get_model_registry, get_session_manager
from backend.core.exceptions import AICoreError, ModelNotFoundError, SessionNotFoundError
from backend.core.interfaces import (
    ConversationSession,
    GenerationRequest,
    GenerationResult,
    ModelInfo,
    ModelSelectRequest,
    SessionCreateRequest,
    SessionListResponse,
)
from backend.core.session import SessionManager
from backend.llm.manager import LLMManager

ai_router = APIRouter(tags=["ai-core"])
LLMManagerDep = Annotated[LLMManager, Depends(get_llm_manager)]
SessionManagerDep = Annotated[SessionManager, Depends(get_session_manager)]


@ai_router.get("/models", response_model=list[ModelInfo])
async def list_models() -> list[ModelInfo]:
    return get_model_registry().list_models()


@ai_router.post("/models/select", response_model=ModelInfo)
async def select_model(payload: ModelSelectRequest, llm: LLMManagerDep) -> ModelInfo:
    try:
        return await llm.select_model(payload.model_id)
    except ModelNotFoundError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc


@ai_router.post("/chat", response_model=GenerationResult)
async def chat(payload: GenerationRequest, llm: LLMManagerDep) -> GenerationResult:
    try:
        return await llm.chat(payload)
    except AICoreError as exc:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE, detail=str(exc)
        ) from exc


@ai_router.get("/sessions", response_model=SessionListResponse)
async def list_sessions(sessions: SessionManagerDep) -> SessionListResponse:
    return SessionListResponse(
        sessions=sessions.list_sessions(),
        active_session_id=sessions.active_session_id(),
    )


@ai_router.post(
    "/sessions", response_model=ConversationSession, status_code=status.HTTP_201_CREATED
)
async def create_session(
    payload: SessionCreateRequest, sessions: SessionManagerDep
) -> ConversationSession:
    return await sessions.create_session(payload.title)


@ai_router.delete("/sessions/{session_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_session(session_id: str, sessions: SessionManagerDep) -> Response:
    try:
        await sessions.delete_session(session_id)
    except SessionNotFoundError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc
    return Response(status_code=status.HTTP_204_NO_CONTENT)


@ai_router.websocket("/chat/stream")
async def chat_stream(websocket: WebSocket, llm: LLMManagerDep) -> None:
    await websocket.accept()
    generation_id = str(uuid4())
    receiver_task: asyncio.Task[None] | None = None

    async def listen_for_cancel() -> None:
        while True:
            message = await websocket.receive_json()
            if message.get("type") == "cancel":
                llm.cancel(generation_id)
                break

    try:
        payload = await websocket.receive_json()
        request = GenerationRequest.model_validate(payload)
        receiver_task = asyncio.create_task(listen_for_cancel())
        async for chunk in llm.stream_chat(request, generation_id=generation_id):
            await websocket.send_json(chunk.model_dump(mode="json"))
    except WebSocketDisconnect:
        llm.cancel(generation_id)
    except AICoreError as exc:
        await websocket.send_json({"type": "error", "content": str(exc)})
    finally:
        if receiver_task is not None:
            receiver_task.cancel()
