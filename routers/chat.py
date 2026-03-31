from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from typing import Any
from uuid import UUID
from database import get_supabase_client
from services.claude_agent import run_agent_loop
from .dependencies import check_rate_limit

router = APIRouter()

class ChatRequest(BaseModel):
    conversation_id: UUID
    message: str

class ChatResponse(BaseModel):
    response: str

@router.post("/{project_id}/chat", response_model=ChatResponse)
async def chat_with_agent(project_id: UUID, req: ChatRequest):
    check_rate_limit(project_id)
    supabase = await get_supabase_client()
    try:
        # Pass conversation_id to the agent loop
        final_response = await run_agent_loop(project_id, req.conversation_id, req.message, supabase)
        return ChatResponse(response=final_response)
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

