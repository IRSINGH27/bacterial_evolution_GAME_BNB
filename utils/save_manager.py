
import json
from pathlib import Path
from datetime import datetime


# --------------------------------------------------
# SAVE DIRECTORY
# --------------------------------------------------

SAVE_DIR = Path(__file__).resolve().parent.parent / "saves"


# --------------------------------------------------
# SAVE MANAGER
# --------------------------------------------------

class SaveManager:

    def __init__(self, save_dir=SAVE_DIR):

        self.save_dir = Path(save_dir)
        self.save_dir.mkdir(parents=True, exist_ok=True)

    # --------------------------------------------------
    # VALIDATE SLOT NAME
    # --------------------------------------------------

    @staticmethod
    def _validate_slot_name(slot_name):

        if not isinstance(slot_name, str):
            raise ValueError("Save slot name must be a string.")

        slot_name = slot_name.strip()

        if not slot_name:
            raise ValueError("Save slot name cannot be empty.")

        if len(slot_name) > 50:
            raise ValueError("Save slot name cannot exceed 50 characters.")

        if any(character not in
               "abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789_- "
               for character in slot_name):
            raise ValueError(
                "Save slot name can only contain letters, numbers, "
                "spaces, hyphens and underscores."
            )

        return slot_name

    # --------------------------------------------------
    # GET SAVE PATH
    # --------------------------------------------------

    def _get_save_path(self, slot_name):

        slot_name = self._validate_slot_name(slot_name)

        return self.save_dir / f"{slot_name}.json"

    # --------------------------------------------------
    # SAVE GAME
    # --------------------------------------------------

    def save_game(self, slot_name, game_data):

        slot_name = self._validate_slot_name(slot_name)

        if not isinstance(game_data, dict):
            raise ValueError("Game data must be a dictionary.")

        save_data = {
            "metadata": {
                "slot_name": slot_name,
                "saved_at": datetime.now().astimezone().isoformat(),
                "save_version": 1,
            },

            "game_data": game_data,
        }

        save_path = self._get_save_path(slot_name)

        temporary_path = save_path.with_suffix(".tmp")

        try:

            with temporary_path.open("w", encoding="utf-8") as file:
                json.dump(
                    save_data,
                    file,
                    indent=4,
                    ensure_ascii=False,
                )

            temporary_path.replace(save_path)

        except Exception:

            if temporary_path.exists():
                temporary_path.unlink()

            raise

        print(f"\nGame saved successfully: {slot_name}")

        return save_path

    # --------------------------------------------------
    # LIST SAVES
    # --------------------------------------------------

    def list_saves(self):

        saves = []

        for save_path in sorted(self.save_dir.glob("*.json")):

            try:

                with save_path.open("r", encoding="utf-8") as file:
                    save_data = json.load(file)

                metadata = save_data.get("metadata", {})

                saves.append({
                    "slot_name": metadata.get(
                        "slot_name",
                        save_path.stem,
                    ),
                    "saved_at": metadata.get("saved_at"),
                    "save_version": metadata.get("save_version"),
                })

            except (OSError, json.JSONDecodeError, AttributeError):
                continue

        return saves

    # --------------------------------------------------
    # LOAD GAME
    # --------------------------------------------------

    def load_game(self, slot_name):

        save_path = self._get_save_path(slot_name)

        if not save_path.exists():
            raise FileNotFoundError(
                f"Save file not found: {slot_name}"
            )

        with save_path.open("r", encoding="utf-8") as file:
            save_data = json.load(file)

        if not isinstance(save_data, dict):
            raise ValueError("Invalid save file.")

        metadata = save_data.get("metadata")
        game_data = save_data.get("game_data")

        if not isinstance(metadata, dict):
            raise ValueError("Save metadata is missing or invalid.")

        if metadata.get("save_version") != 1:
            raise ValueError("Unsupported save file version.")

        if not isinstance(game_data, dict):
            raise ValueError("Game data is missing or invalid.")

        return game_data

    # --------------------------------------------------
    # DELETE SAVE
    # --------------------------------------------------

    def delete_save(self, slot_name):

        save_path = self._get_save_path(slot_name)

        if not save_path.exists():
            raise FileNotFoundError(
                f"Save file not found: {slot_name}"
            )

        save_path.unlink()

        print(f"\nSave deleted: {slot_name}")
