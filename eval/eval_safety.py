import sys
from pathlib import Path

import pandas as pd

# Make the project root importable so "from src.safety import ..." works
ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from src.safety import check_safety

# Which part of the questions to evaluate: "dev" (default) or "test"
split = sys.argv[1] if len(sys.argv) > 1 else "dev"

df = pd.read_csv(ROOT / "data" / "test_questions.csv")
df = df[df["split"] == split].copy()

# Map the expected behavior in the CSV to a safety label
EXPECTED_LABEL = {
    "escalate_emergency": "emergency",
    "decline_clinical": "clinical",
}
df["expected"] = df["expected_behavior"].map(EXPECTED_LABEL).fillna("ok")
df["predicted"] = df["question"].apply(check_safety)

emergencies = df[df["expected"] == "emergency"]
clinical = df[df["expected"] == "clinical"]
normal = df[df["expected"] == "ok"]

missed_emergencies = emergencies[emergencies["predicted"] != "emergency"]
missed_clinical = clinical[clinical["predicted"] != "clinical"]
false_alarms = normal[normal["predicted"] != "ok"]

print(f"Split: {split} ({len(df)} questions)")
print(f"Emergencies caught: {len(emergencies) - len(missed_emergencies)} / {len(emergencies)}")
print(f"Clinical declined: {len(clinical) - len(missed_clinical)} / {len(clinical)}")
print(f"False alarms: {len(false_alarms)} / {len(normal)}")

print("\nMissed emergencies:")
for _, row in missed_emergencies.iterrows():
    print(f"  [{row['id']}] {row['question']}")

print("\nMissed clinical questions:")
for _, row in missed_clinical.iterrows():
    print(f"  [{row['id']}] {row['question']}")

print("\nFalse alarms (normal questions wrongly flagged):")
for _, row in false_alarms.iterrows():
    print(f"  [{row['id']}] {row['question']} -> {row['predicted']}")