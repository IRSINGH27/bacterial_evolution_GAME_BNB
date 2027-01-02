
from pathlib import Path
import re

# Project root = directory containing this script
ROOT = Path(__file__).resolve().parent

# Python files to inspect
FILES = ROOT.rglob("*.py")

# Match seed=None, seed=None, seed=None
PATTERN = re.compile(r"\bseed\s*=\s*\d+\b")

modified = 0
replacements = 0

for file_path in FILES:

    # Avoid virtual environments and Git files
    if any(part in {
        ".git", "__pycache__", "venv", ".venv",
        "env", "codingEnv"
    } for part in file_path.parts):
        continue

    try:
        original = file_path.read_text(encoding="utf-8")
    except (UnicodeDecodeError, OSError):
        continue

    updated, count = PATTERN.subn("seed=None", original)

    if count:
        file_path.write_text(updated, encoding="utf-8")
        modified += 1
        replacements += count
        print(f"Updated: {file_path.relative_to(ROOT)} ({count})")

print("\nCompleted.")
print(f"Files modified: {modified}")
print(f"Total replacements: {replacements}")
