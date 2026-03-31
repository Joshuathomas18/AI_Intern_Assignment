import asyncio
import os
import sys

# Add the project root to sys.path
sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))

from dotenv import load_dotenv
from services.tools import analyze_image

# Load your GEMINI_API_KEY from .env
load_dotenv()

async def test_real_image():
    print("Starting Gemini Vision Test (Local File Support)...\n")
    
    # Path to the test asset (relative to the project root)
    image_url = os.path.join(os.path.dirname(__file__), "data", "ship.jpg")
    
    question = "Analyze this image. What are the dominant objects, colors, and the overall setting? Be highly detailed."
    
    print(f"Reading local image from: {image_url}")
    print(f"Asking Gemini: '{question}'\n")
    
    try:
        # This tests your EXACT production tool function
        result = await analyze_image(image_url, question)
        print("Gemini Response:")
        print("-" * 40)
        print(result)
        print("-" * 40)
    except Exception as e:
        print(f"Test Failed: {e}")

if __name__ == "__main__":
    asyncio.run(test_real_image())
