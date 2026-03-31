import os
import httpx
import mimetypes
from typing import Any
from uuid import UUID
from google import genai
from google.genai import types
from database import get_supabase_client

# Configure the new officially supported Gemini Client
client = genai.Client(api_key=os.getenv("GEMINI_API_KEY"))

async def fetch_image_bytes(image_url: str) -> bytes:
    """Helper to download image bytes asynchronously without blocking the event loop."""
    headers = {
        "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36"
    }
    async with httpx.AsyncClient() as http_client:
        response = await http_client.get(image_url, headers=headers)
        response.raise_for_status()
        return response.content

async def analyze_image(image_source: str, question: str) -> str:
    """
    Uses Gemini to analyze an image. 
    Accepts BOTH a web URL or a local file path with dynamic MIME detection.
    """
    try:
        image_bytes = None
        
        # 1. Detect the MIME type dynamically
        mime_type, _ = mimetypes.guess_type(image_source)
        # Fallback to jpeg for safety
        mime_type = mime_type or "image/jpeg"
        
        # 2. Check if the input is a local file
        if os.path.exists(image_source):
            print(f"DEBUG: Reading local file: {image_source}")
            with open(image_source, "rb") as f:
                image_bytes = f.read()
                
        # 3. If it's not a local file, assume it's a web URL
        elif image_source.startswith("http://") or image_source.startswith("https://"):
            print(f"DEBUG: Fetching remote URL: {image_source}")
            # Maintain our previously implemented User-Agent fix
            headers = {
                "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36"
            }
            async with httpx.AsyncClient() as http_client:
                response = await http_client.get(image_source, headers=headers)
                response.raise_for_status()
                image_bytes = response.content
        else:
            return "Error: Image source must be a valid local file path or a web URL."

        # 4. Package it with the dynamic mime_type
        image_part = types.Part.from_bytes(
            data=image_bytes,
            mime_type=mime_type
        )
        
        # 5. Call Gemini (using aio for async support)
        prompt = f"Analyze this image based on the following request: {question}"
        response = await client.aio.models.generate_content(
            model='gemini-2.5-flash',
            contents=[prompt, image_part]
        )
        
        return response.text
        
    except Exception as e:
        return f"Gemini Analysis Failed: {str(e)}"

async def generate_image(project_id: UUID, prompt: str) -> str:
    """
    Mocks image generation, but CRITICALLY saves the record to the database
    so the project state is maintained.
    """
    supabase = await get_supabase_client()
    
    # Using Pollinations AI for a free, no-auth mock image generation 
    formatted_prompt = prompt.replace(" ", "%20")
    pollinations_url = f"https://image.pollinations.ai/prompt/{formatted_prompt}?width=1024&height=1024&nologo=true"
    
    # Ping Pollinations to see if it's up; if not, fallback to Placehold.co
    mock_url = pollinations_url
    try:
        async with httpx.AsyncClient() as http_client:
            res = await http_client.head(pollinations_url, timeout=3.0)
            if res.status_code != 200:
                mock_url = f"https://placehold.co/1024x1024/000000/FFFFFF.jpeg?text=Generated+Mockup\\n{formatted_prompt[:20]}"
    except Exception:
        mock_url = f"https://placehold.co/1024x1024/000000/FFFFFF.jpeg?text=Generated+Mockup\\n{formatted_prompt[:20]}"
    
    try:
        # We MUST log this in the database so the /projects/{id}/images endpoint works
        await supabase.table('images').insert({
            "project_id": str(project_id),
            "prompt": prompt,
            "url": mock_url,
            "generation_api": "mock-pollinations"
        }).execute()
        
        return f"Image generated successfully. URL: {mock_url}"
    except Exception as e:
        return f"Failed to save image to database: {str(e)}"

async def write_memory(project_id: UUID, key: str, value: str) -> str:
    """
    Writes key-value JSON to project_memories table.
    Uses UPSERT so Claude can update existing memories without violating unique constraints.
    """
    supabase = await get_supabase_client()
    try:
        # The unique constraint on (project_id, key) allows upserting safely
        await supabase.table('project_memories').upsert({
            "project_id": str(project_id),
            "key": key,
            "value": value,
            "category": "general",
            "source": "chat"
        }, on_conflict="project_id,key").execute()
        
        return f"Successfully saved memory for key: '{key}'"
    except Exception as e:
        return f"Database error writing memory: {str(e)}"

async def read_memory(project_id: UUID, key: str) -> str:
    """Reads value from project_memories table."""
    supabase = await get_supabase_client()
    try:
        response = await supabase.table('project_memories').select('value').eq('project_id', str(project_id)).eq('key', key).execute()
        
        if not response.data:
            return f"No memory found for key: '{key}'. You may need to ask the user or write it first."
            
        return response.data[0]['value']
    except Exception as e:
        return f"Database error reading memory: {str(e)}"
