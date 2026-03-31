from fastapi import APIRouter, Depends, HTTPException, BackgroundTasks
from uuid import UUID
from database import get_supabase_client
from models.schemas import AgentJobDB
from services.sub_agent import summarize_project_state
from .dependencies import check_rate_limit

# We use two routers here because they mount at different base paths in main.py
# router mounts at /projects
# jobs_router mounts at /jobs
router = APIRouter()
jobs_router = APIRouter()

@router.post("/{project_id}/agent/organize", response_model=AgentJobDB)
async def trigger_organize(project_id: UUID, background_tasks: BackgroundTasks):
    check_rate_limit(project_id)
    supabase = await get_supabase_client()
    
    try:
        # Create the pending job using the correct table name: agent_runs
        response = await supabase.table("agent_runs").insert({
            "project_id": str(project_id),
            "status": "pending",
            "agent_type": "brief_organiser",
            "triggered_by": "api"
        }).execute()
        
        if not response.data:
            raise HTTPException(status_code=400, detail="Failed to initialize agent run")
        
        job_data = response.data[0]
        
        # Trigger background task safely using FastAPI background tasks
        background_tasks.add_task(summarize_project_state, job_data["id"], project_id)
        
        return job_data
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Database error: {str(e)}")

@jobs_router.get("/{job_id}", response_model=AgentJobDB)
async def get_job_status(job_id: UUID):
    supabase = await get_supabase_client()
    
    try:
        # Corrected table name here as well
        response = await supabase.table("agent_runs").select("*").eq("id", str(job_id)).execute()
        
        if not response.data:
            raise HTTPException(status_code=404, detail="Agent run not found")
            
        return response.data[0]
        
    except Exception as e:
        if isinstance(e, HTTPException):
            raise e
        raise HTTPException(status_code=500, detail=f"Database error: {str(e)}")
