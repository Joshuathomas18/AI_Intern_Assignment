import os
import json
from uuid import UUID
from datetime import datetime, timezone
from anthropic import AsyncAnthropic
from database import get_supabase_client

async def summarize_project_state(job_id: str, project_id: UUID):
    """
    Background task to summarize project state asynchronously using Claude.
    Extracts key decisions and tech stack, saving them to project_memories.
    """
    db = await get_supabase_client()
    client = AsyncAnthropic(api_key=os.getenv("ANTHROPIC_API_KEY"))
    
    try:
        # 1. Mark as running
        await db.table("agent_runs").update({
            "status": "running",
            "started_at": datetime.now(timezone.utc).isoformat()
        }).eq("id", job_id).execute()
        
        # 2. Fetch all raw project data and chat history
        project_res = await db.table("projects").select("*").eq("id", str(project_id)).execute()
        if not project_res.data:
            raise ValueError("Project not found")
        project_data = project_res.data[0]
        
        messages_res = await db.table("messages").select("role, content").eq("project_id", str(project_id)).order("created_at").execute()
        
        # Compile a massive text dump of the history for the sub-agent to read
        history_dump = "\n".join([f"{m['role']}: {m['content']}" for m in messages_res.data])
        
        # 3. Force Claude to output structured JSON using a required Tool
        summary_tool = {
            "name": "record_organized_state",
            "description": "Records the distilled project state into discrete categories.",
            "input_schema": {
                "type": "object",
                "properties": {
                    "tech_stack": {"type": "string", "description": "The finalized tech stack decisions"},
                    "key_decisions": {"type": "string", "description": "Important architectural or product decisions made"},
                    "personas": {"type": "string", "description": "Target users or personas discussed"},
                    "pending_tasks": {"type": "string", "description": "What the user needs to do next"}
                },
                "required": ["tech_stack", "key_decisions", "personas", "pending_tasks"]
            }
        }

        prompt = f"""
        You are a background data-organization agent. Review the following project brief and chat history.
        Extract the core knowledge and use the record_organized_state tool to save it.
        
        Project Name: {project_data.get('name')}
        Project Description: {project_data.get('description')}
        
        Chat History:
        {history_dump}
        """

        response = await client.messages.create(
            model="claude-haiku-4-5-20251001",
            max_tokens=250,
            messages=[{"role": "user", "content": prompt}],
            tools=[summary_tool],
            tool_choice={"type": "tool", "name": "record_organized_state"} # FORCE the tool use
        )

        # 4. Extract the JSON from the forced tool call
        extracted_data = {}
        for block in response.content:
            if block.type == "tool_use" and block.name == "record_organized_state":
                extracted_data = block.input
                break

        if not extracted_data:
            raise ValueError("Claude failed to use the structuring tool.")

        # 5. Save the structured data into the project_memories table
        # We use upsert so subsequent runs update the existing keys rather than duplicating
        for key, value in extracted_data.items():
            await db.table("project_memories").upsert({
                "project_id": str(project_id),
                "key": key,
                "value": str(value),
                "category": "summary",
                "source": "agent"
            }, on_conflict="project_id,key").execute()

        # 6. Mark as completed and save the payload
        await db.table("agent_runs").update({
            "status": "completed",
            "output": extracted_data,
            "completed_at": datetime.now(timezone.utc).isoformat()
        }).eq("id", job_id).execute()

    except Exception as e:
        # 7. Graceful failure logging
        await db.table("agent_runs").update({
            "status": "failed",
            "error": str(e),
            "completed_at": datetime.now(timezone.utc).isoformat()
        }).eq("id", job_id).execute()
