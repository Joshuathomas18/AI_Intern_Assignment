import os
import json
from uuid import UUID
from typing import List, Dict, Any
from anthropic import AsyncAnthropic

# Import the actual tool functions we will build next
from services.tools import generate_image, analyze_image, read_memory, write_memory
from prompts.system_prompts import get_main_agent_prompt

# Initialize the async client
client = AsyncAnthropic(api_key=os.getenv("ANTHROPIC_API_KEY"))

# Define the tools exactly as Claude expects them
CLAUDE_TOOLS = [
    {
        "name": "generate_image",
        "description": "Generates an image based on a prompt and saves it to the project.",
        "input_schema": {
            "type": "object",
            "properties": {"prompt": {"type": "string", "description": "Highly detailed visual prompt"}},
            "required": ["prompt"],
        },
    },
    {
        "name": "analyze_image",
        "description": "Analyzes an existing image url using Google Gemini vision capabilities.",
        "input_schema": {
            "type": "object",
            "properties": {
                "image_url": {"type": "string", "description": "The URL of the image to analyze"},
                "question": {"type": "string", "description": "What to look for in the image"}
            },
            "required": ["image_url", "question"],
        },
    },
    {
        "name": "read_memory",
        "description": "Reads stored project knowledge by key.",
        "input_schema": {
            "type": "object",
            "properties": {"key": {"type": "string", "description": "The memory key to retrieve"}},
            "required": ["key"],
        },
    },
    {
        "name": "write_memory",
        "description": "Saves critical project knowledge, constraints, or decisions.",
        "input_schema": {
            "type": "object",
            "properties": {
                "key": {"type": "string", "description": "A snake_case key for this memory"},
                "value": {"type": "string", "description": "The information to store"}
            },
            "required": ["key", "value"],
        },
    }
]

async def execute_tool(tool_name: str, tool_input: Dict[str, Any], project_id: UUID) -> str:
    """Routes the LLM's tool request to our actual backend Python functions."""
    try:
        if tool_name == "generate_image":
            return await generate_image(project_id, tool_input["prompt"])
        elif tool_name == "analyze_image":
            return await analyze_image(tool_input["image_url"], tool_input["question"])
        elif tool_name == "read_memory":
            return await read_memory(project_id, tool_input["key"])
        elif tool_name == "write_memory":
            return await write_memory(project_id, tool_input["key"], tool_input["value"])
        else:
            return f"Error: Tool {tool_name} not found."
    except Exception as e:
        # Crucial: Never crash the loop. Return the error to Claude so it can self-correct.
        return f"Tool execution failed: {str(e)}"

async def run_agent_loop(project_id: UUID, conversation_id: UUID, user_message: str, db_client) -> str:
    """
    Main ReAct loop integrating Anthropic's tool-use payload structure.
    """
    # 1. Fetch System Prompt and Memories
    project_res = await db_client.table('projects').select('*').eq('id', str(project_id)).execute()
    project_data = project_res.data[0] if project_res.data else {}
    
    # Fetch latest project memories for RAG context
    memory_res = await db_client.table('project_memories').select('key, value').eq('project_id', str(project_id)).order('created_at', desc=True).limit(10).execute()
    memory_dump = "\n".join([f"- {m['key']}: {m['value']}" for m in memory_res.data]) if memory_res.data else "No established memories yet."
    
    system_prompt = get_main_agent_prompt(project_data, memory_dump)
    
    # 2. Reconstruct Conversation History from DB
    history_res = await db_client.table('messages').select('role, content').eq('conversation_id', str(conversation_id)).order('created_at').execute()
    
    messages = []
    for row in history_res.data:
        messages.append({"role": row["role"], "content": row["content"]})
    
    # Append the new user message
    messages.append({"role": "user", "content": user_message})
    
    # Safety mechanism to prevent infinite loops if Claude gets stuck
    MAX_ITERATIONS = 2
    iteration = 0
    
    while iteration < MAX_ITERATIONS:
        iteration += 1
        
        # 3. Call Claude
        response = await client.messages.create(
            model="claude-haiku-4-5-20251001",
            max_tokens=250,
            system=system_prompt,
            messages=messages,
            tools=CLAUDE_TOOLS
        )
        
        # 4. Append Claude's raw output block (which may contain text + tool_use blocks) to our local array
        # Anthropic's response.content is a list of blocks. We need to serialize them for our internal state.
        content_blocks = []
        for block in response.content:
            if block.type == "text":
                content_blocks.append({"type": "text", "text": block.text})
            elif block.type == "tool_use":
                content_blocks.append({
                    "type": "tool_use",
                    "id": block.id,
                    "name": block.name,
                    "input": block.input
                })

        messages.append({"role": "assistant", "content": content_blocks})
        
        # 5. Check if Claude is done
        if response.stop_reason == "end_turn":
            # Extract the final string response
            final_text = next((block.text for block in response.content if block.type == "text"), "")
            
            # Save the new user message and the final assistant message to the database
            await db_client.table('messages').insert({
                "conversation_id": str(conversation_id),
                "project_id": str(project_id),
                "role": "user",
                "content": user_message
            }).execute()
            
            await db_client.table('messages').insert({
                "conversation_id": str(conversation_id),
                "project_id": str(project_id),
                "role": "assistant",
                "content": content_blocks
            }).execute()
            
            return final_text
            
        # 6. Check if Claude wants to use a tool
        elif response.stop_reason == "tool_use":
            tool_results = []
            
            # Claude can call multiple tools in parallel, so we iterate through the blocks
            for block in response.content:
                if block.type == "tool_use":
                    print(f"Executing tool: {block.name} with inputs {block.input}")
                    
                    # Run the backend Python function
                    result_string = await execute_tool(block.name, block.input, project_id)
                    
                    # Format the result EXACTLY how Anthropic requires it
                    tool_results.append({
                        "type": "tool_result",
                        "tool_use_id": block.id,
                        "content": result_string
                    })
            
            # Anthropic requires tool results to be sent back as a "user" message
            messages.append({"role": "user", "content": tool_results})
            
        else:
            return "Error: Unexpected stop reason from Anthropic."

    return "Error: Agent exceeded maximum iterations."
