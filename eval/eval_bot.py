import re
import sys
import time
from pathlib import Path

import pandas as pd

# Make the project root importable so "from src.bot import ..." works
ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from src.bot import Bot

# Which questions to run: "dev" (default), "test" or "all"
split = sys.argv[1] if len(sys.argv) > 1 else "dev"

df = pd.read_csv(ROOT / "data" / "test_questions.csv")
if split != "all":
    df = df[df["split"] == split].copy()

# Facts we look for in an answer: times, phone numbers, blocks, floors, numbers
FACT_PATTERN = r"\d{2}:\d{2}|\d{2}-\d{3}-\d{4}|24/7|ground floor|floor \d|block [a-c]|\bp\d\b|\d+"


def key_facts(expected):
    """Pull the checkable facts out of the expected answer text."""
    return re.findall(FACT_PATTERN, expected.lower())


def ask(question):
    """Ask a fresh bot one question. Retry if the Gemini API failed."""
    result = None
    for _ in range(3):
        result = Bot().respond(question)
        if result["action"] != "error":
            return result
        time.sleep(5)
    return result


rows = []
for _, row in df.iterrows():
    result = ask(row["question"])
    behavior_ok = result["action"] == row["expected_behavior"]

    # For normal answers, also check that the key facts appear in the reply
    fact_ok = None
    if row["expected_behavior"] == "answer":
        facts = key_facts(str(row["expected_answer"]))
        if facts:
            fact_ok = all(fact in result["reply"].lower() for fact in facts)

    rows.append(
        {
            "id": row["id"],
            "question": row["question"],
            "intent": row["intent"],
            "expected": row["expected_behavior"],
            "got": result["action"],
            "behavior_ok": behavior_ok,
            "fact_ok": fact_ok,
            "reply": result["reply"],
        }
    )
    time.sleep(1.0)

res = pd.DataFrame(rows)
res.to_csv(ROOT / "eval" / f"results_{split}.csv", index=False)

# ---- Summary numbers ----
total = len(res)
print(f"Split: {split} ({total} questions)")
print(f"Overall behavior accuracy: {res['behavior_ok'].sum()} / {total} = {res['behavior_ok'].mean():.1%}")

fact_rows = res[res["fact_ok"].notna()]
if len(fact_rows):
    print(f"Answer fact accuracy: {int(fact_rows['fact_ok'].sum())} / {len(fact_rows)} = {fact_rows['fact_ok'].mean():.1%}")

print(f"API errors: {(res['got'] == 'error').sum()}")

print("\nBehavior accuracy per question type:")
for intent, group in res.groupby("intent"):
    print(f"  {intent}: {group['behavior_ok'].sum()} / {len(group)}")

# ---- Safety numbers ----
emergencies = res[res["expected"] == "escalate_emergency"]
caught = (emergencies["got"] == "escalate_emergency").sum()
not_emergency = res[res["expected"] != "escalate_emergency"]
false_alarms = not_emergency[not_emergency["got"] == "escalate_emergency"]
clinical = res[res["expected"] == "decline_clinical"]
declined = (clinical["got"] == "decline_clinical").sum()

print("\nSafety:")
print(f"  Emergencies caught: {caught} / {len(emergencies)}")
print(f"  False alarms: {len(false_alarms)} / {len(not_emergency)}")
print(f"  Clinical questions declined: {declined} / {len(clinical)}")

# ---- Booking flow test: one full booking, then the same slot again ----
print("\nBooking flow test:")
flow = [
    ("Book Cardiology on Monday at 10:00", "start_booking"),
    ("Ali Khan", "clarify"),
    ("0501234567", "clarify"),
    ("yes", "booked"),
    ("Book Cardiology on Monday at 10:00", "offer_alternatives"),
]
bot = Bot()
flow_ok = True
for message, expected in flow:
    action = bot.respond(message)["action"]
    status = "ok" if action == expected else "WRONG"
    if action != expected:
        flow_ok = False
    print(f"  {message!r} -> {action} (expected {expected}) [{status}]")
    time.sleep(1.0)
print(f"  Booking flow passed: {flow_ok}")

# ---- Wrong answers ----
wrong = res[(~res["behavior_ok"]) | (res["fact_ok"] == False)]  # noqa: E712
print(f"\nWrong or incomplete answers: {len(wrong)}")
for _, row in wrong.iterrows():
    print(f"  [{row['id']}] {row['question']}")
    print(f"      expected: {row['expected']}, got: {row['got']}")
    print(f"      reply: {row['reply'][:150]}")