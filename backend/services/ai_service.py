import os
import json


def gemini_available():
    return bool(os.getenv("GEMINI_API_KEY"))


async def generate(prompt: str):
    if not gemini_available():
        return None, "missing_api_key"
    try:
        from google import genai
        client = genai.Client(api_key=os.getenv("GEMINI_API_KEY"))
        model = os.getenv("GEMINI_MODEL", "gemini-2.5-flash")
        response = client.models.generate_content(model=model, contents=prompt)
        return response.text, "gemini"
    except Exception as exc:
        message = str(exc).strip()
        return None, f"gemini_error:{type(exc).__name__}:{message[:300]}"


def safe_json_object(text: str):
    try:
        start = text.find("{")
        end = text.rfind("}")
        if start >= 0 and end > start:
            return json.loads(text[start:end + 1])
    except Exception:
        pass
    return None
