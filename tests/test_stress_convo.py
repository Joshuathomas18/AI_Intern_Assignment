import requests
import time

API_BASE = "http://127.0.0.1:8000"

# The chaotic edge-case conversation
CONVERSATION_MOCK = [
    "Let's brainstorm the MVP for Tariff Titan, a cross-border customs clearance platform. Our primary users will be SMEs importing electronics.",
    "Actually, scratch the electronics part. Let's pivot the target market to B2B e-commerce sellers across all categories. Save this target market to memory.",
    "What should the main dashboard look like for those users?",
    "Generate a mockup image of that exact dashboard interface we just discussed.",
    "Wait, what was our target market again? Just making sure you remember the pivot."
]

def run_stress_test():
    print("Starting Full Conversation Stress Test...\n")
    
    # 1. Create Project
    print("--- Step 1: Initializing Project ---")
    res = requests.post(f"{API_BASE}/projects/", json={
        "name": "Tariff Titan Load Test",
        "description": "Stress testing multi-turn conversations and sub-agent extraction.",
        "goals": ["Test memory persistence", "Test async summarization"],
        "tech_stack": ["FastAPI", "Supabase", "Claude 3 Haiku"]
    })
    
    if res.status_code != 200:
        print(f"Failed to create project: {res.text}")
        return
        
    project = res.json()
    project_id = project["id"]
    print(f"Created Project: {project_id}\n")

    # 2. Initialize Conversation
    print("--- Step 1.5: Initializing Conversation ---")
    conv_res = requests.post(f"{API_BASE}/projects/{project_id}/conversations", json={
        "project_id": project_id,
        "title": "Stress Test Session"
    })
    conversation_id = conv_res.json()["id"]
    print(f"Created Conversation: {conversation_id}\n")
    
    # 3. Simulate Full Conversation Loop
    print("--- Step 2: Firing Chat Sequence ---")
    for i, msg in enumerate(CONVERSATION_MOCK, 1):
        print(f"\nUser (Turn {i}): {msg}")
        
        # Hit the chat endpoint with conversation_id
        chat_res = requests.post(f"{API_BASE}/projects/{project_id}/chat", json={
            "conversation_id": conversation_id,
            "message": msg
        })
        
        if chat_res.status_code == 200:
            print(f"Claude: {chat_res.json().get('response', 'No text returned')}")
        elif chat_res.status_code == 429:
            print("Rate Limit hit! Sleeping for 10 seconds (enforcing 3s cooldown + buffer)...")
            time.sleep(10)
            # Retry once
            chat_res = requests.post(f"{API_BASE}/projects/{project_id}/chat", json={
                "conversation_id": conversation_id,
                "message": msg
            })
            print(f"Claude: {chat_res.json().get('response', 'No text returned')}")
        else:
            print(f"Chat Error: {chat_res.status_code} - {chat_res.text}")
        
        # Add a small delay for rate limit safety
        time.sleep(3)
            
    # 4. Trigger Background Sub-Agent
    print("\n--- Step 3: Triggering Async Sub-Agent ---")
    agent_res = requests.post(f"{API_BASE}/projects/{project_id}/agent/organize")
    print(f"Triggered: {agent_res.json()}")
    
    print("Waiting 10 seconds for background worker to summarize history...")
    time.sleep(10)
    
    # 5. Verify Sub-Agent Result (polling)
    job_id = agent_res.json()["id"]
    print(f"\n--- Step 4: Final Database Verification (Job {job_id}) ---")
    status_res = requests.get(f"{API_BASE}/jobs/{job_id}")
    print(f"Final Sub-Agent State: {status_res.json()}")

    print("\nTest Complete! Check your Supabase 'project_memory' table.")
    print(f"Look for project_id: {project_id}")

if __name__ == "__main__":
    run_stress_test()
