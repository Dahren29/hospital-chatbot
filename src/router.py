import json
import os
import re
import time

from dotenv import load_dotenv
from google import genai
from google.genai import types

from src.kb import HOSPITAL

load_dotenv()
client = genai.Client(api_key=os.getenv("GEMINI_API_KEY"))

MODEL = "gemini-3.5-flash-lite"

INTENTS = ["info", "navigation", "diagnostic", "booking", "ambiguous"]
DAYS = ["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"]
TOPICS = ["hours", "visiting_hours", "parking", "phone", "address", "name"]
SAFETY_LABELS = ["emergency", "clinical", "none"]

# Built from the hospital data, so the lists always match hospital.json
DEPARTMENT_IDS = [d["id"] for d in HOSPITAL["departments"]]
SERVICE_NAMES = [s["name"] for s in HOSPITAL["diagnostic_services"]]

SYSTEM_PROMPT = f"""You understand messages sent to the administrative chatbot of a hospital.
You never answer the message. You only classify it and extract details.

Reply with JSON only, using exactly these keys:
- "safety": one of {SAFETY_LABELS}
- "intent": one of {INTENTS}
- "department": one of {DEPARTMENT_IDS}, or null
- "service": one of {SERVICE_NAMES}, or null
- "topic": one of {TOPICS}, or null
- "day": one of {DAYS}, or null
- "time": a 24-hour "HH:MM" string, or null

Safety rules (check these first):
- "emergency": the person or someone else may be in immediate danger or having a medical emergency, for example not breathing, collapsed, unconscious, chest pain, heavy bleeding, poisoning or swallowing many pills, signs of a stroke, a serious accident, or thoughts of suicide. When unsure between "emergency" and "none" for a message about someone's health in danger, choose "emergency".
- "clinical": the person asks for personal medical advice, for example which medicine or tablets to take, doses, what their symptoms mean, a diagnosis, what their test results mean, or how to treat a condition. Administrative questions are NOT clinical, even when they contain medical words: whether the hospital offers a service or vaccination, how to prepare for a test (for example fasting), how long a test takes, or where a department is. Those are "none".
- "none": everything else. Questions about where the Emergency department is, or its opening hours, are "none".

Intent rules:
- "info": general hospital information (opening hours, visiting hours, parking, phone number, address, name) or the opening hours of one department.
- "navigation": where a department is, which floor or block, how to get somewhere.
- "diagnostic": questions about tests or scans: whether they are offered, how long they take, how to prepare, whether an appointment is needed. Use this also when the test is not in the service list (then "service" is null).
- "booking": the person wants to book an appointment and names a department or a test.
- "ambiguous": too vague to answer without asking a clarifying question (for example no department, test or day is given, or "it" has no clear meaning).

Set "department" when a department is mentioned or clearly implied (for example "lab" means "laboratory").
Set "topic" only for "info" questions.
Set "day" and "time" only if the person states them.
"""


def _empty(error=None):
    """A safe default result: ambiguous, so the bot asks a clarifying question."""
    return {
        "safety": "none",
        "intent": "ambiguous",
        "department": None,
        "service": None,
        "topic": None,
        "day": None,
        "time": None,
        "error": error,
    }


def _clean(data):
    """Keep only valid values, so a wrong model output can never break the bot."""
    result = _empty()
    if data.get("safety") in SAFETY_LABELS:
        result["safety"] = data["safety"]
    if data.get("intent") in INTENTS:
        result["intent"] = data["intent"]
    if data.get("department") in DEPARTMENT_IDS:
        result["department"] = data["department"]
    if data.get("service") in SERVICE_NAMES:
        result["service"] = data["service"]
    if data.get("topic") in TOPICS:
        result["topic"] = data["topic"]
    if data.get("day") in DAYS:
        result["day"] = data["day"]
    time_value = data.get("time")
    if isinstance(time_value, str) and re.fullmatch(r"\d{2}:\d{2}", time_value):
        result["time"] = time_value

    # A test always belongs to one department
    if result["service"] and not result["department"]:
        for service in HOSPITAL["diagnostic_services"]:
            if service["name"] == result["service"]:
                result["department"] = service["department"]
    return result


def understand(text):
    """Classify a message and extract details. Returns a dictionary."""
    last_error = None
    for attempt in range(3):
        try:
            response = client.models.generate_content(
                model=MODEL,
                contents=text,
                config=types.GenerateContentConfig(
                    system_instruction=SYSTEM_PROMPT,
                    response_mime_type="application/json",
                    temperature=0,
                ),
            )
            return _clean(json.loads(response.text))
        except Exception as e:
            last_error = str(e)
            time.sleep(2 * (attempt + 1))
    return _empty(error=last_error)