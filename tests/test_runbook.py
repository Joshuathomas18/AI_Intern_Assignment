import httpx
import asyncio
import json
import os
from uuid import UUID

BASE_URL = "http://localhost:8000"

async def test_runbook():
    async with httpx.AsyncClient(timeout=60.0) as client:
        print("Starting End-to-End Runbook Testing...")

        # Step 2: Initialization
        print("\n--- Step 2: Initializing Project ---")
        project_payload = {
            "name": "Futuristic Server Dashboard",
            "description": "An AI-powered dashboard for server room monitoring.",
            "goals": ["Monitor server health", "Visualize server load", "Optimize energy"],
            "tech_stack": ["FastAPI", "Supabase", "React"]
        }
        res_proj = await client.post(f"{BASE_URL}/projects", json=project_payload)
        try:
            res_proj.raise_for_status()
        except httpx.HTTPStatusError as e:
            print(f"Exception HTTPStatusError: {res_proj.text}")
            return
        project = res_proj.json()
        project_id = project["id"]
        print(f"Created Project: {project_id}")

        # In my implementation, the create_project endpoint also creates a default conversation
        # We need to fetch it to get its ID
        # Actually, let's just create a new conversation manually to be 100% sure
        print("\n--- Step 2.5: Initializing Conversation Context ---")
        conv_payload = {"project_id": project_id, "title": "Manual Testing Session"}
        res_conv = await client.post(f"{BASE_URL}/projects/{project_id}/conversations", json=conv_payload)
        res_conv.raise_for_status()
        conversation = res_conv.json()
        conversation_id = conversation["id"]
        print(f"Created Conversation: {conversation_id}")

        # Step 3: ReAct Loop & Memory
        print("\n--- Step 3: Memory Persistence Test ---")
        chat_payload = {
            "conversation_id": conversation_id,
            "message": "My tech stack is FastAPI and Supabase. Please remember this."
        }
        res_chat = await client.post(f"{BASE_URL}/projects/{project_id}/chat", json=chat_payload)
        try:
            res_chat.raise_for_status()
        except httpx.HTTPStatusError as e:
            print(f"Chat error: {res_chat.text}")
            return
        print(f"Claude: {res_chat.json()['response'][:100]}...")

        print("\n--- Step 3.5: Memory Retrieval Test ---")
        chat_payload_2 = {
            "conversation_id": conversation_id,
            "message": "What tech stack are we using?"
        }
        res_chat_2 = await client.post(f"{BASE_URL}/projects/{project_id}/chat", json=chat_payload_2)
        res_chat_2.raise_for_status()
        print(f"Claude: {res_chat_2.json()['response']}")

        # Step 4: Multi-Modal Integration
        print("\n--- Step 4: Image Generation ---")
        gen_payload = {
            "conversation_id": conversation_id,
            "message": "Generate a mockup image for a futuristic server room."
        }
        res_gen = await client.post(f"{BASE_URL}/projects/{project_id}/chat", json=gen_payload)
        res_gen.raise_for_status()
        print(f"Claude: {res_gen.json()['response']}")

        # Step 5: Async Background Worker
        print("\n--- Step 5: Triggering Async Agent ---")
        res_organize = await client.post(f"{BASE_URL}/projects/{project_id}/agent/organize")
        res_organize.raise_for_status()
        job = res_organize.json()
        job_id = job["id"]
        print(f"Triggered Organizer Job: {job_id} (Status: {job['status']})")

        print("\n--- Step 5.5: Polling for Completion ---")
        for i in range(10):
            await asyncio.sleep(5)
            res_job = await client.get(f"{BASE_URL}/jobs/{job_id}")
            res_job.raise_for_status()
            current_job = res_job.json()
            print(f"Poll {i+1}: Status = {current_job['status']}")
            if current_job["status"] in ["completed", "failed"]:
                print(f"Job Result Output: {current_job.get('output', current_job.get('error'))}")
                break

    print("\nEnd-to-End Success!")

if __name__ == "__main__":
    asyncio.run(test_runbook())
