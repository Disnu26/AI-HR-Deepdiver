import httpx
from app.config import settings

async def generate_response(prompt: str) -> str:
    """
    Sends a prompt to the configured Ollama instance and returns the response.
    """
    url = f"{settings.OLLAMA_BASE_URL}/api/generate"
    payload = {
        "model": settings.OLLAMA_MODEL,
        "prompt": prompt,
        "stream": False,
        "options": {
            "temperature": 0.3, # Low temperature for more deterministic outputs
            "num_predict": 150  # Limit token usage
        }
    }

    try:
        async with httpx.AsyncClient(timeout=300.0) as client:
            response = await client.post(url, json=payload)
            response.raise_for_status()
            data = response.json()
            return data.get("response", "").strip()
    except Exception as e:
        import traceback
        traceback.print_exc()
        print(f"Error calling Ollama: {e!r}")
        return "Error: Unable to generate follow-up question. Proceeding to next topic."
