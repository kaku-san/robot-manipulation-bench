"""Explicit opt-in for a single visual review. No automatic retries."""
from base64 import b64encode
from http.client import HTTPSConnection
import json
import os

from .supervise import CUES, GRIPS, validate

MODEL = "gpt-6.3-astra"


def request_body(png, prompt, ids):
    choice = {"type": "object", "additionalProperties": False,
              "properties": {"phase": {"type": "string", "enum": list(CUES)},
                             "grip": {"type": "string", "enum": list(GRIPS)}},
              "required": ["phase", "grip"]}
    rows = {str(i): choice for i in ids}
    schema = {"type": "object", "additionalProperties": False,
              "properties": rows, "required": list(rows)}
    image = "data:image/png;base64," + b64encode(png).decode("ascii")
    return {
        "model": MODEL, "store": False, "reasoning": {"effort": "medium"},
        "max_output_tokens": 1800,
        "input": [{"role": "user", "content": [
            {"type": "input_text", "text": prompt},
            {"type": "input_image", "image_url": image, "detail": "high"}]}],
        "text": {"format": {"type": "json_schema", "name": "grip_review",
                            "strict": True, "schema": schema}},
    }


def review(path, prompt, ids):
    key = os.environ.get("OPENAI_API_KEY")
    if not key:
        raise RuntimeError("OPENAI_API_KEY required")
    payload = request_body(path.read_bytes(), prompt, ids)
    conn = HTTPSConnection("api.openai.com", timeout=90)
    try:
        conn.request("POST", "/v1/responses", json.dumps(payload).encode(),
                     {"Authorization": "Bearer " + key, "Content-Type": "application/json"})
        response = conn.getresponse()
        if response.status != 200:
            raise RuntimeError(f"Astra review stopped with HTTP {response.status}. No retry.")
        result = json.loads(response.read())
    finally:
        conn.close()
    messages = [c for item in result.get("output", []) if item.get("type") == "message"
                for c in item["content"]]
    if (result.get("status") != "completed" or len(messages) != 1
            or messages[0].get("type") != "output_text"):
        raise RuntimeError("No complete decision. The simulator stopped before the next step.")
    return validate(json.loads(messages[0]["text"]), ids), result.get("usage", {})
