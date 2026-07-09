from __future__ import annotations

from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, status

from backend.core.container import get_tool_manager
from backend.tools.manager import ToolManager
from backend.tools.schemas import (
    ToolExecutionRecord,
    ToolExecutionRequest,
    ToolHistoryResponse,
    ToolListResponse,
    ToolMetadata,
)

tools_router = APIRouter(tags=["tools"])
ToolManagerDep = Annotated[ToolManager, Depends(get_tool_manager)]


@tools_router.get("/tools", response_model=ToolListResponse)
async def list_tools(tools: ToolManagerDep) -> ToolListResponse:
    return ToolListResponse(tools=tools.list_tools())


@tools_router.get("/tools/history", response_model=ToolHistoryResponse)
async def tool_history(tools: ToolManagerDep) -> ToolHistoryResponse:
    return ToolHistoryResponse(history=tools.history())


@tools_router.get("/tools/{tool_name}", response_model=ToolMetadata)
async def tool_details(tool_name: str, tools: ToolManagerDep) -> ToolMetadata:
    try:
        return tools.get_tool(tool_name)
    except KeyError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc


@tools_router.post("/tools/execute", response_model=ToolExecutionRecord)
async def execute_tool(
    payload: ToolExecutionRequest,
    tools: ToolManagerDep,
) -> ToolExecutionRecord:
    return await tools.execute(payload)
