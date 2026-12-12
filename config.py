import os
from dotenv import load_dotenv
load_dotenv()

API_KEY = os.getenv("OPENAI_API_KEY")
BASE_URL = os.getenv("OPENAI_BASE_URL", "https://api.openai.com/v1")
MODEL_ID = os.getenv("MODEL_ID")
MAX_TOKENS = int(os.getenv("MAX_TOKENS", "8000"))

if not API_KEY:
    raise ValueError("OPENAI_API_KEY is not configured")

if not MODEL_ID:
    raise ValueError("MODEL_ID is not configured")
