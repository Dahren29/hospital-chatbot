import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
MAIN = ROOT / "data" / "test_questions.csv"

# Usage: python eval/eval_blind.py [csv_file_name] [split_label]
csv_name = sys.argv[1] if len(sys.argv) > 1 else "blind_questions.csv"
label = sys.argv[2] if len(sys.argv) > 2 else "blind"
BLIND = ROOT / "data" / csv_name

# eval_bot.py reads data/test_questions.csv, so we swap the file in temporarily
backup = MAIN.read_text(encoding="utf-8")
try:
    MAIN.write_text(BLIND.read_text(encoding="utf-8"), encoding="utf-8")
    subprocess.run([sys.executable, str(ROOT / "eval" / "eval_bot.py"), label], check=False)
finally:
    MAIN.write_text(backup, encoding="utf-8")
    print("\nOriginal test_questions.csv restored.")