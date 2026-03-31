import httpx
import asyncio
import json
import time

BASE_URL = "http://127.0.0.1:8000"

async def test_live_fire():
    async with httpx.AsyncClient(timeout=60.0) as client:
        print("Starting Live Fire Test Sequence...\n")

        # Step 0: Create Project
        print("--- Step 0: Initializing Project ---")
        project_payload = {
            "name": "Live Fire Test Project",
            "description": "Testing the final agentic loop and tools.",
            "goals": ["Verify Haiku reasoning", "Verify Tool circuit breakers"],
            "tech_stack": ["FastAPI", "Supabase", "Anthropic Haiku"]
        }
        res = await client.post(f"{BASE_URL}/projects", json=project_payload)
        project = res.json()
        project_id = project["id"]
        print(f"Created Project: {project_id}\n")

        # Step 1: Write Memory
        print("--- Step 1: Testing Memory Write (via Chat) ---")
        chat_payload = {
            "conversation_id": project_id, # Our mock conversation init uses project_id as first ID
            "message": "My target audience for this project is college students. Save this to memory."
        }
        # In our actual code, the project init creates a conversation, but for the test, 
        # let's just fetch the conversation first to be safe or use the project_id as it was initialized
        conv_res = await client.post(f"{BASE_URL}/projects/{project_id}/conversations", json={"project_id": project_id, "title": "Test Context"})
        conversation_id = conv_res.json()["id"]

        chat_payload["conversation_id"] = conversation_id
        res = await client.post(f"{BASE_URL}/projects/{project_id}/chat", json=chat_payload)
        data = res.json()
        if "response" not in data:
            print(f"Chat Failure! Response: {data}")
            return
        print(f"Claude: {data['response']}\n")
        
        # Cooldown for rate limit
        await asyncio.sleep(3)

        # Step 2: Read Memory
        print("--- Step 2: Testing Memory Read ---")
        chat_payload["message"] = "Can you remind me who my target audience is?"
        res = await client.post(f"{BASE_URL}/projects/{project_id}/chat", json=chat_payload)
        data = res.json()
        if "response" not in data:
            print(f"Chat Failure! Response: {data}")
            return
        print(f"Claude: {data['response']}\n")

        # Cooldown for rate limit
        await asyncio.sleep(3)

        # Step 3: Tool Delegation (Image Gen)
        print("--- Step 3: Testing Image Gen Tool ---")
        chat_payload["message"] = "Generate a mockup image of a futuristic server room."
        res = await client.post(f"{BASE_URL}/projects/{project_id}/chat", json=chat_payload)
        data = res.json()
        if "response" not in data:
            print(f"Chat Failure! Response: {data}")
            return
        print(f"Claude (Image Tool Result): {data['response']}\n")

        # Cooldown for rate limit
        await asyncio.sleep(3)

        # Step 4: Async Sub-Agent
        print("--- Step 4: Testing Async Sub-Agent ---")
        res = await client.post(f"{BASE_URL}/projects/{project_id}/agent/organize")
        job = res.json()
        print(f"Triggered Organize Job: {job['id']} (Status: {job['status']})")
        
        print("\nWaiting for sub-agent completion...")
        for _ in range(10):
            await asyncio.sleep(2)
            status_res = await client.get(f"{BASE_URL}/jobs/{job['id']}")
            status_data = status_res.json()
            print(f"  Current Status: {status_data['status']}")
            if status_data['status'] in ['completed', 'failed']:
                if status_data['status'] == 'completed':
                    print(f"Job Finished! Output: {json.dumps(status_data['output'], indent=2)}")
                else:
                    print(f"Job Failed! Error: {status_data.get('error')}")
                break

if __name__ == "__main__":
    asyncio.run(test_live_fire())
