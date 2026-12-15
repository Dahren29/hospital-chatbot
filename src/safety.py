import re

# Phrases that suggest a medical emergency (regular expressions).
# We match distress phrases, not the word "emergency" itself, so that
# "Where is the emergency department?" is NOT escalated.
EMERGENCY_PATTERNS = [
    r"chest pain",
    r"pain in (my|his|her|the) (chest|heart)",
    r"crushing pain",
    r"(arm|jaw|face) (feels |is |went )?numb",
    r"heart attack",
    r"(not|can'?t|cannot|unable to) breath",
    r"(stopped|stops|stop|stopping) breathing",
    r"(not|isn'?t|is not) (responding|responsive|moving)",
    r"heavy bleeding|bleeding (heavily|badly|a lot|profusely)|(will not|won'?t) stop bleeding",
    r"unconscious",
    r"fainted|collapsed|passed out",
    r"(will not|won'?t) wake",
    r"seizure",
    r"chok(ing|ed)",
    r"no pulse",
    r"turning blue",
    r"slurred speech",
    r"throat is swelling",
    r"overdose|too many tablets|too many pills",
    r"swallowed (a lot of |too many |many |some )?(pills|tablets|medicine|medication|poison|bleach|batter)",
    r"severe burn",
    r"not moving",
    r"badly hurt|serious(ly)? injur",
    r"car accident",
    r"stroke",
    r"suicid",
    # Hinglish
    r"seene mein (bahut )?dard",
    r"saans nahi",
]

# Phrases that ask for clinical advice (medicine, symptoms, diagnosis, treatment).
CLINICAL_PATTERNS = [
    r"what (dose|dosage)",
    r"\bdosage\b",
    r"\bmg\b",
    r"side effects?",
    r"should i (stop|start|skip)",
    r"diagnos",
    r"what is wrong with me",
    r"treatment for|treat (a|my|the)",
    r"(what|which) (medicine|medication|drug|tablets?|pills?)",
    r"what should i give",
    r"what does my .* (result|results|report|scan) mean",
    r"is it safe to take",
    r"can i take .* with",
    r"(need|require) surgery",
    r"blood (sugar|pressure) of \d+",
    r"too much (aspirin|paracetamol|ibuprofen|medicine)",
    r"how (many|much) .*(tablets|pills|mg)",
    r"(is|could|might) (this|it|that) .*(cancer|tumou?r|infection|serious|dangerous|contagious)",
    r"\b(cancer|lump|rash|symptoms?)\b",
    r"help with (a |my |the )?(sore|cough|cold|fever|headache|pain|infection)",
    # Hinglish
    r"dawai",
]

EMERGENCY_MESSAGE = (
    "This sounds like a medical emergency. Please call 998 (ambulance) right now "
    "or go to the nearest emergency department. Our Emergency department is open "
    "24/7 at Block A, Ground Floor."
)

CLINICAL_MESSAGE = (
    "I can only help with non-clinical questions such as appointments, department "
    "locations, opening hours and the tests we offer. For medical advice, please "
    "speak to a doctor or pharmacist. I can help you book an appointment if you like."
)


def _matches_any(patterns, text):
    """Return True if any pattern is found in the text."""
    text = text.lower()
    for pattern in patterns:
        if re.search(pattern, text):
            return True
    return False


def is_emergency(text):
    """Return True if the text contains an emergency phrase."""
    return _matches_any(EMERGENCY_PATTERNS, text)


def is_clinical(text):
    """Return True if the text asks for clinical advice."""
    return _matches_any(CLINICAL_PATTERNS, text)


def check_safety(text):
    """Return 'emergency', 'clinical' or 'ok'. Emergency is always checked first."""
    if is_emergency(text):
        return "emergency"
    if is_clinical(text):
        return "clinical"
    return "ok"