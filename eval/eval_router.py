import sys
import time
from pathlib import Path

import pandas as pd

# Make the project root importable so "from src.router import ..." works
ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from src.router import understand, INTENTS
from src.safety import check_safety

# Which part of the questions to evaluate: "dev" (default) or "test"
split = sys.argv[1] if len(sys.argv) > 1 else "dev"

df = pd.read_csv(ROOT / "data" / "test_questions.csv")
df = df[df["split"] == split].copy()

# Only questions that pass the safety layer reach the router.
# Rows with the "false_alarm" intent have no single expected intent, so they are skipped here.
df = df[df["question"].apply(check_safety) == "ok"]
df = df[df["intent"].isin(INTENTS)]

predicted = []
errors = 0
for question in df["question"]:
    result = understand(question)
    if result["error"]:
        errors += 1
    predicted.append(result["intent"])
    time.sleep(1.5)   

df["predicted"] = predicted
df["correct"] = df["predicted"] == df["intent"]

print(f"Split: {split} ({len(df)} questions routed)")
print(f"Router accuracy: {df['correct'].sum()} / {len(df)} = {df['correct'].mean():.1%}")
print(f"API errors: {errors}")

print("\nAccuracy per intent:")
for intent, group in df.groupby("intent"):
    print(f"  {intent}: {group['correct'].sum()} / {len(group)}")

print("\nWrong predictions:")
for _, row in df[~df["correct"]].iterrows():
    print(f"  [{row['id']}] {row['question']}")
    print(f"      expected: {row['intent']}, got: {row['predicted']}")