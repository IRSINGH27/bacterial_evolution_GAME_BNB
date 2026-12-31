
import json
from pathlib import Path
from datetime import datetime


# --------------------------------------------------
# SAVE DIRECTORY
# --------------------------------------------------

SAVE_DIR = Path(__file__).resolve().parent.parent / "saves"

CURRENT_SAVE_VERSION = 3

SUPPORTED_SAVE_VERSIONS = (1, 2, 3)


# --------------------------------------------------
# SAVE MANAGER
# --------------------------------------------------

class SaveManager:

    def __init__(self, save_dir=SAVE_DIR):

        self.save_dir = Path(save_dir)
        self.save_dir.mkdir(parents=True, exist_ok=True)

    # --------------------------------------------------
    # VALIDATE SCHEMA VERSION
    # --------------------------------------------------

    @staticmethod
    def _validate_schema_version(schema_version):

        if (
            not isinstance(schema_version, int)
            or isinstance(schema_version, bool)
            or schema_version not in SUPPORTED_SAVE_VERSIONS
        ):
            raise ValueError(
                f"Unsupported game save schema: {schema_version}"
            )

        return schema_version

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
            raise ValueError(
                "Save slot name cannot exceed 50 characters."
            )

        allowed_characters = (
            "abcdefghijklmnopqrstuvwxyz"
            "ABCDEFGHIJKLMNOPQRSTUVWXYZ"
            "0123456789_- "
        )

        if any(
            character not in allowed_characters
            for character in slot_name
        ):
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
            raise ValueError(
                "Game data must be a dictionary."
            )

        schema_version = self._validate_schema_version(
            game_data.get("schema_version")
        )

        game_config = game_data.get("game_config", {})

        if not isinstance(game_config, dict):
            raise ValueError(
                "Game configuration must be a dictionary."
            )

        game_section = game_config.get("game", {})

        if not isinstance(game_section, dict):
            raise ValueError(
                "Game configuration section is invalid."
            )

        player_count = game_section.get("player_count")

        save_data = {
            "metadata": {
                "slot_name": slot_name,
                "saved_at": datetime.now().astimezone().isoformat(),
                "save_version": CURRENT_SAVE_VERSION,
                "schema_version": schema_version,
                "player_count": player_count,
            },
            "game_data": game_data,
        }

        save_path = self._get_save_path(slot_name)

        temporary_path = save_path.with_suffix(".tmp")

        try:

            with temporary_path.open(
                "w",
                encoding="utf-8",
            ) as file:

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

        print(
            f"\nGame saved successfully: {slot_name}"
        )

        return save_path

    # --------------------------------------------------
    # LIST SAVES
    # --------------------------------------------------

    def list_saves(self):

        saves = []

        for save_path in sorted(
            self.save_dir.glob("*.json")
        ):

            try:

                with save_path.open(
                    "r",
                    encoding="utf-8",
                ) as file:

                    save_data = json.load(file)

                if not isinstance(save_data, dict):
                    continue

                metadata = save_data.get("metadata", {})

                if not isinstance(metadata, dict):
                    continue

                saves.append({
                    "slot_name": metadata.get(
                        "slot_name",
                        save_path.stem,
                    ),
                    "saved_at": metadata.get("saved_at"),
                    "save_version": metadata.get("save_version"),
                    "schema_version": metadata.get("schema_version"),
                    "player_count": metadata.get("player_count"),
                })

            except (
                OSError,
                json.JSONDecodeError,
                AttributeError,
            ):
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

        try:

            with save_path.open(
                "r",
                encoding="utf-8",
            ) as file:

                save_data = json.load(file)

        except json.JSONDecodeError as error:

            raise ValueError(
                f"Save file contains invalid JSON: {slot_name}"
            ) from error

        if not isinstance(save_data, dict):

            raise ValueError(
                "Invalid save file."
            )

        metadata = save_data.get("metadata")
        game_data = save_data.get("game_data")

        if not isinstance(metadata, dict):

            raise ValueError(
                "Save metadata is missing or invalid."
            )

        save_version = metadata.get("save_version")

        if (
            not isinstance(save_version, int)
            or isinstance(save_version, bool)
            or save_version not in SUPPORTED_SAVE_VERSIONS
        ):

            raise ValueError(
                f"Unsupported save file version: {save_version}"
            )

        if not isinstance(game_data, dict):

            raise ValueError(
                "Game data is missing or invalid."
            )

        schema_version = self._validate_schema_version(
            game_data.get("schema_version")
        )

        metadata_schema_version = metadata.get(
            "schema_version"
        )

        if metadata_schema_version != schema_version:

            raise ValueError(
                "Save metadata and game data schema versions "
                "do not match."
            )

        return {
            "metadata": metadata,
            "game_data": game_data,
        }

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

        print(
            f"\nSave deleted: {slot_name}"
        )
