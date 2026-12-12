from config import MAX_TOKENS,API_KEY,BASE_URL,MODEL_ID
from openai import OpenAI

client = OpenAI(
    api_key=API_KEY,
    base_url=BASE_URL, 
)

def chat(messages: list, tools: list | None = None):
    params = {
        "model": MODEL_ID,
        "input": messages,
        "max_output_tokens": MAX_TOKENS
    }

    if tools:
        params["tools"] = tools

    response = client.responses.create(**params)
    return response
