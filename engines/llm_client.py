
import os

from dotenv import load_dotenv
from google import genai


# Locate the ESG project folder
PROJECT_ROOT = os.path.dirname(
    os.path.dirname(os.path.abspath(__file__))
)

# Load environment configuration
load_dotenv(os.path.join(PROJECT_ROOT, ".env"))

API_KEY = os.getenv("GEMINI_API_KEY")
MODEL = os.getenv(
    "GEMINI_MODEL",
    "gemini-3.5-flash-lite"
)

# Initialize Gemini
client = None

if API_KEY:
    client = genai.Client(api_key=API_KEY)


def get_llm_status():
    if client is None:
        return {
            "provider": "Google Gemini",
            "status": "Offline",
            "message": "API key missing"
        }

    return {
        "provider": "Google Gemini",
        "status": "Configured",
        "model": MODEL,
        "message": "Gemini client initialized"
    }


def generate_response(prompt):
    if client is None:
        raise RuntimeError("Gemini API key is missing.")

    if not prompt or not prompt.strip():
        raise ValueError("Prompt cannot be empty.")

    interaction = client.interactions.create(
        model=MODEL,
        input=prompt
    )

    if not interaction.output_text:
        raise RuntimeError("Gemini returned an empty response.")

    return interaction.output_text
