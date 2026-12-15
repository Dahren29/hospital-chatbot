import sys
from pathlib import Path

# Make the project root importable so "from src.router import ..." works
ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from src.router import understand

questions = [
    "Where is the pharmacy?",
    "Where is the reception?",
    "I want to book an appointment with Cardiology on Monday at 10:00",
    "Can I book an MRI for Tuesday at 14:00?",
]

for question in questions:
    result = understand(question)
    print(question)
    print("  intent:", result["intent"])
    print("  error:", result["error"])