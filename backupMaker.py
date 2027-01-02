
from pathlib import Path
import re

ROOT = Path(".")
BACKUP_DIR = ROOT / "backups" / "seed_replacement"

pattern = re.compile(r"\bseeds\s*=\s*\d+\b")

modified_files = []

for file_path in ROOT.rglob("*.py"):

    if any(part in {".git", ".venv", "venv", "__pycache__", "backups"}
           for part in file_path.parts):
        continue

    original = file_path.read_text(encoding="utf-8")
    updated, count = pattern.subn("seeds=None", original)

    if count == 0:
        continue

    # Preserve the directory structure inside the backup folder.
    backup_path = BACKUP_DIR / file_path.relative_to(ROOT)
    backup_path.parent.mkdir(parents=True, exist_ok=True)
    backup_path.write_text(original, encoding="utf-8")

    file_path.write_text(updated, encoding="utf-8")

    modified_files.append((file_path, count))

print("\nSeed replacement complete.")

for file_path, count in modified_files:
    print(f"{file_path}: {count} replacement(s)")

print(f"\nModified files: {len(modified_files)}")
print(f"Backups stored in: {BACKUP_DIR.resolve()}")
