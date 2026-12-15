import json
from pathlib import Path

DATA_PATH = Path(__file__).resolve().parent.parent / "data" / "hospital.json"

# Extra words people use for departments and services
DEPARTMENT_ALIASES = {
    "lab": "laboratory",
    "heart": "cardiology",
    "bones": "orthopedics",
    "skin": "dermatology",
    "children": "pediatrics",
    "kids": "pediatrics",
    "registration": "reception",
}

SERVICE_ALIASES = {
    "echo": "Echocardiogram",
    "ct": "CT scan",
    "scan": None,  # too vague, handled by the router later
}


def load_hospital():
    """Read the hospital data file and return it as a dictionary."""
    with open(DATA_PATH, encoding="utf-8") as f:
        return json.load(f)


HOSPITAL = load_hospital()


def get_department(dept_id):
    """Return a department by its id, or None."""
    for dept in HOSPITAL["departments"]:
        if dept["id"] == dept_id:
            return dept
    return None


def find_department(text):
    """Return the department mentioned in the text, or None."""
    text = text.lower()
    for dept in HOSPITAL["departments"]:
        if dept["name"].lower() in text:
            return dept
    for word, dept_id in DEPARTMENT_ALIASES.items():
        if word in text.split():
            return get_department(dept_id)
    return None


def find_service(text):
    """Return the diagnostic service mentioned in the text, or None."""
    text = text.lower()
    for service in HOSPITAL["diagnostic_services"]:
        if service["name"].lower() in text:
            return service
    for word, name in SERVICE_ALIASES.items():
        if name and word in text.split():
            for service in HOSPITAL["diagnostic_services"]:
                if service["name"] == name:
                    return service
    return None