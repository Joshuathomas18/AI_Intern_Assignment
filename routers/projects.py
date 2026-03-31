from fastapi import APIRouter, Depends, HTTPException
from typing import List
from uuid import UUID
from database import get_supabase_client
from models.schemas import ProjectCreate, ProjectDB, ImageDB, ConversationCreate, ConversationDB

router = APIRouter()

@router.post("", response_model=ProjectDB)
async def create_project(project: ProjectCreate):
    """Creates a new project and initializes a default conversation."""
    supabase = await get_supabase_client()
    try:
        # 1. Insert the project
        proj_res = await supabase.table("projects").insert(project.model_dump()).execute()
        if not proj_res.data:
            raise HTTPException(status_code=400, detail="Failed to create project")
        
        new_project = proj_res.data[0]
        
        # 2. Automatically initialize a default conversation for this project
        await supabase.table("conversations").insert({
            "project_id": new_project["id"],
            "title": "Initial Consultation"
        }).execute()
        
        return new_project
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@router.get("/{project_id}", response_model=ProjectDB)
async def get_project(project_id: UUID):
    supabase = await get_supabase_client()
    response = await supabase.table("projects").select("*").eq("id", str(project_id)).execute()
    if not response.data:
        raise HTTPException(status_code=404, detail="Project not found")
    return response.data[0]

@router.post("/{project_id}/conversations", response_model=ConversationDB)
async def create_conversation(project_id: UUID, conversation: ConversationCreate):
    supabase = await get_supabase_client()
    # Override project_id from URL
    conv_data = conversation.model_dump()
    conv_data["project_id"] = str(project_id)
    response = await supabase.table("conversations").insert([conv_data]).execute()
    if not response.data:
        raise HTTPException(status_code=400, detail="Failed to create conversation context")
    return response.data[0]

@router.get("/{project_id}/images", response_model=List[ImageDB])
async def get_project_images(project_id: UUID):
    supabase = await get_supabase_client()
    response = await supabase.table("images").select("*").eq("project_id", str(project_id)).execute()
    return response.data

