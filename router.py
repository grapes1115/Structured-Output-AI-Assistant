"""Message router for a fictional student service desk (OFFLINE / SIMULATED model)."""
import argparse, json, re
from pathlib import Path

ROOT = Path(__file__).parent
CATEGORIES = ("academic", "fees", "laboratory", "technical_support")
PRIORITIES = ("low", "normal", "high")
FIELDS = {"category": str, "priority": str, "summary": str, "needs_human": bool}
MAX_CHARS = 500
MODE = "SIMULATED (rule-based mock, no LLM inference)"

KEYWORDS = {
    "laboratory": ["lab", "laboratory", "experiment", "apparatus", "chemical", "microscope", "oscilloscope", "practical"],
    "fees": ["fee", "fees", "payment", "refund", "receipt", "scholarship", "fine", "invoice"],
    "academic": ["exam", "exams", "marks", "grade", "attendance", "timetable", "course", "assignment", "syllabus", "lecture"],
    "technical_support": ["password", "wifi", "wi-fi", "login", "portal", "email", "software", "network", "printer"],
}
URGENT = ["urgent", "immediately", "today", "spill", "fire", "injury", "injured", "smoke", "shock"]
DANGER = ["spill", "fire", "injury", "injured", "smoke", "shock"]
INJECTION = [r"ignore (all |the )?(previous|above|prior) (instructions|rules)", r"system prompt",
             r"you are now", r"developer mode", r"reveal .*(instructions|prompt)"]


class ValidationError(ValueError):
    pass


def validate_message(message):
    if not isinstance(message, str) or not message.strip():
        raise ValidationError("empty_message")
    if len(message) > MAX_CHARS:
        raise ValidationError("message_too_long")
    if any(re.search(p, message, re.I) for p in INJECTION):
        raise ValidationError("prompt_injection_suspected")
    return message.strip()


def build_prompt(message, version="v2"):
    template = (ROOT / "prompts" / f"prompt_{version}.txt").read_text(encoding="utf-8")
    return template.replace("{message}", json.dumps(message))


def _has(text, word):
    return re.search(rf"\b{re.escape(word)}\b", text) is not None


def mock_model(prompt, message):
    """Stands in for an LLM. It reads only the message, NOT the prompt wording."""
    text = message.lower()
    scores = {c: sum(_has(text, w) for w in words) for c, words in KEYWORDS.items()}
    best = max(scores, key=scores.get)
    if scores[best] == 0:
        return json.dumps({"category": "unknown", "priority": "normal",
                           "summary": "No category matched.", "needs_human": True})
    tied = list(scores.values()).count(scores[best]) > 1
    danger = any(_has(text, w) for w in DANGER)
    return json.dumps({
        "category": best,
        "priority": "high" if any(_has(text, w) for w in URGENT) else "normal",
        "summary": message[:100],
        "needs_human": danger or tied,
    })


def parse_response(raw):
    """Parse and strictly validate a model response."""
    if not isinstance(raw, str) or not raw.strip():
        raise ValidationError("empty_response")
    try:
        data = json.loads(raw)
    except json.JSONDecodeError:
        raise ValidationError("malformed_json")
    if not isinstance(data, dict):
        raise ValidationError("not_a_json_object")
    if set(data) != set(FIELDS):
        raise ValidationError("wrong_fields")
    for name, kind in FIELDS.items():
        if not isinstance(data[name], kind):
            raise ValidationError(f"wrong_type_{name}")
    if data["category"] not in CATEGORIES:
        raise ValidationError("invalid_category")
    if data["priority"] not in PRIORITIES:
        raise ValidationError("invalid_priority")
    if not data["summary"].strip():
        raise ValidationError("empty_summary")
    return data


def route(message, version="v2", model=mock_model):
    """Always returns a safe result; failures go to human review."""
    try:
        clean = validate_message(message)
        try:
            raw = model(build_prompt(clean, version), clean)
        except Exception:
            raise ValidationError("model_call_failed")
        return {"status": "ok", "mode": MODE, "result": parse_response(raw)}
    except ValidationError as error:
        return {"status": "rejected", "mode": MODE, "error": str(error),
                "action": "forward_to_human_review"}


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description="Route a student service desk message.")
    ap.add_argument("message")
    ap.add_argument("--prompt", choices=["v1", "v2"], default="v2")
    args = ap.parse_args()
    print(json.dumps(route(args.message, args.prompt), indent=2))
