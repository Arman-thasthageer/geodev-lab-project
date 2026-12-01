from pathlib import Path

# Resolve paths relative to this script, not the terminal's current directory.
WEEK_FOLDER = Path(__file__).resolve().parent
PROJECT_FOLDER = WEEK_FOLDER.parents[1]
DATA_FOLDER = WEEK_FOLDER / "data"
INPUT_FOLDER = DATA_FOLDER / "input"

INPUT_FOLDER.mkdir(parents=True, exist_ok=True)

print("Project folder:", PROJECT_FOLDER)
print("Week 13 folder:", WEEK_FOLDER)
print("Data folder:", DATA_FOLDER)
print("Input folder:", INPUT_FOLDER)
print("Input folder exists:", INPUT_FOLDER.exists())
