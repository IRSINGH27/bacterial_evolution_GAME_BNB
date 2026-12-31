
import json
from pathlib import Path
from collections import Counter


def inspect(data, path="$", depth=0, max_depth=12):

    indent = "  " * depth

    if depth > max_depth:
        print(f"{indent}MAX DEPTH")
        return

    if isinstance(data, dict):
        print(f"{indent}{path}: dict")

        for key, value in data.items():
            inspect(value, f"{path}.{key}", depth + 1, max_depth)

    elif isinstance(data, list):
        print(f"{indent}{path}: list ({len(data)} items)")

        if not data:
            return

        types = Counter(type(x).__name__ for x in data)
        print(f"{indent}  Item types: {dict(types)}")

        # Show all keys shared or present across dictionary items
        dict_items = [x for x in data if isinstance(x, dict)]

        if dict_items:
            all_keys = sorted(set().union(*(x.keys() for x in dict_items)))

            for key in all_keys:
                values = [x[key] for x in dict_items if key in x]
                print(f"{indent}  .{key}: present in {len(values)}/{len(dict_items)} items")

                inspect(values[0], f"{path}[*].{key}", depth + 2, max_depth)

        else:
            inspect(data[0], f"{path}[0]", depth + 1, max_depth)

    else:
        print(f"{indent}{path}: {type(data).__name__}")

def main():

    save_dir = Path("saves")
    files = sorted(save_dir.glob("*.json"))

    if not files:
        print("No saves found.")
        return

    for i, file in enumerate(files, 1):
        print(f"{i}. {file.name}")

    choice = int(input("\nSelect save: ")) - 1

    if not 0 <= choice < len(files):
        print("Invalid selection.")
        return

    with open(files[choice], encoding="utf-8") as f:
        data = json.load(f)

    print("\n========== SAVE SCHEMA ==========\n")
    inspect(data)

    events = data["game_data"]["history"]["events"]

    print("\n========== EVENT TYPES ==========")
    print(sorted(set(event["event_type"] for event in events)))

    print("\n========== EVENT COUNTS ==========")
    for event_type in sorted(set(event["event_type"] for event in events)):
        matching = [e for e in events if e["event_type"] == event_type]
        print(f"\n{event_type}: {len(matching)}")
        print(json.dumps(matching[0], indent=4))


if __name__ == "__main__":
    main()
