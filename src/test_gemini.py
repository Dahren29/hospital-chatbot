import os
from dotenv import load_dotenv
from google import genai

# Load the variables from the .env file
load_dotenv()
api_key = os.getenv("GEMINI_API_KEY")

if not api_key:
    print("API key not found. Check your .env file.")
else:
    # Connect to Gemini and send a test question
    client = genai.Client(api_key=api_key)
    response = client.models.generate_content(
                model="gemini-3.5-flash-lite",
        contents="Say hello in one short sentence.",
    )
    print(response.text)