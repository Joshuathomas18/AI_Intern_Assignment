import asyncio
import os
import sys

# Add the project root to sys.path so we can import services and database
sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))

from dotenv import load_dotenv
from database import get_supabase_client
from services.tools import write_memory, read_memory, generate_image, analyze_image

# Ensure env vars (like GEMINI_API_KEY and SUPABASE_URL) are loaded
load_dotenv()

async def run_infrastructure_tests():
    print("Starting Infrastructure & Google Tool Tests...\n")
    supabase = await get_supabase_client()

    # 1. Test Project Creation (DB Integrity)
    print("--- 1. Testing Supabase CRUD ---")
    try:
        proj_res = await supabase.table("projects").insert({
            "name": "Tariff Titan MVP",
            "description": "FinTech cross-border customs clearance platform",
            "status": "active"
        }).execute()
        
        project_id = proj_res.data[0]["id"]
        print(f"Project successfully created. ID: {project_id}")
    except Exception as e:
        print(f"DB Error: {e}")
        return

    # 2. Test Memory Tools (Key-Value Upserting)
    print("\n--- 2. Testing Memory Read/Write ---")
    try:
        # Write
        write_res = await write_memory(project_id, "tech_stack", "FastAPI, Supabase, Gemini Vision")
        print(f"Write Memory: {write_res}")
        
        # Read
        read_res = await read_memory(project_id, "tech_stack")
        print(f"Read Memory: {read_res}")
    except Exception as e:
        print(f"Memory Error: {e}")

    # 3. Test Image Generation Mock & DB Logging
    print("\n--- 3. Testing Mock Generation & DB Linking ---")
    try:
        img_prompt = "Futuristic shipping container with holographic data overlay"
        img_res = await generate_image(project_id, img_prompt)
        print(f"Image Gen: {img_res}")
        
        # Extract the URL from the response string (basic parsing for the test)
        mock_url = img_res.split("URL: ")[-1]
    except Exception as e:
        print(f"Image Gen Error: {e}")
        return

    # 4. Test Google Gemini Vision SDK
    print("\n--- 4. Testing Gemini Multimodal Analysis ---")
    try:
        question = "What are the primary colors and objects in this image?"
        print(f"Sending to Gemini: {mock_url}")
        gemini_res = await analyze_image(mock_url, question)
        print(f"Gemini Response:\n{gemini_res}")
    except Exception as e:
        print(f"Gemini Error: {e}")

if __name__ == "__main__":
    asyncio.run(run_infrastructure_tests())
