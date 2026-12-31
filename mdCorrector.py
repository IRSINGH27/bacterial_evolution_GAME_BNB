
from pathlib import Path
import re


PROJECT_ROOT = Path(__file__).resolve().parent

EXCLUDED_DIRECTORIES = {
    ".git",
    ".venv",
    "venv",
    "__pycache__",
    "node_modules",
}

DISPLAY_MATH_PATTERN = re.compile(
    r"\\\[(.*?)\\\]",
    re.DOTALL
)

INLINE_MATH_PATTERN = re.compile(
    r"\\\((.*?)\\\)",
    re.DOTALL
)


def convert_math(text: str) -> str:
    """Convert LaTeX delimiters to Markdown-compatible delimiters."""

    text = DISPLAY_MATH_PATTERN.sub(
        lambda match: "$$\n" + match.group(1).strip() + "\n$$",
        text
    )

    text = INLINE_MATH_PATTERN.sub(
        lambda match: "$" + match.group(1).strip() + "$",
        text
    )

    return text


def process_markdown_file(path: Path) -> bool:
    """Convert math in a Markdown file while preserving code blocks."""

    original = path.read_text(encoding="utf-8")

    # Split the document into fenced code and non-code sections.
    parts = re.split(
        r"(```.*?```|~~~.*?~~~)",
        original,
        flags=re.DOTALL
    )

    updated_parts = []

    for index, part in enumerate(parts):
        # Odd-indexed sections are fenced code blocks.
        if index % 2 == 1:
            updated_parts.append(part)
        else:
            updated_parts.append(convert_math(part))

    updated = "".join(updated_parts)

    if updated == original:
        return False

    # Preserve the original file before modifying it.
    backup_path = path.with_name(path.name + ".bkp")

    if not backup_path.exists():
        backup_path.write_text(
            original,
            encoding="utf-8"
        )

    path.write_text(
        updated,
        encoding="utf-8"
    )

    print(f"[UPDATED] {path.relative_to(PROJECT_ROOT)}")

    if backup_path.exists():
        print(f"[BACKUP]  {backup_path.relative_to(PROJECT_ROOT)}")

    return True


def find_markdown_files():
    """Find all Markdown files, excluding generated and dependency folders."""

    for path in PROJECT_ROOT.rglob("*.md"):
        if any(
            directory in EXCLUDED_DIRECTORIES
            for directory in path.parts
        ):
            continue

        if path.name.endswith(".bkp"):
            continue

        yield path


def main():
    markdown_files = sorted(find_markdown_files())

    updated_count = 0
    unchanged_count = 0

    print(f"Project: {PROJECT_ROOT}")
    print(f"Markdown files found: {len(markdown_files)}")
    print("-" * 50)

    for path in markdown_files:
        if process_markdown_file(path):
            updated_count += 1
        else:
            unchanged_count += 1

    print("-" * 50)
    print("Conversion complete.")
    print(f"Updated files:   {updated_count}")
    print(f"Unchanged files: {unchanged_count}")
    print(f"Total files:     {len(markdown_files)}")


if __name__ == "__main__":
    main()
