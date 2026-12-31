from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional


@dataclass
class GameHistory:
    """Chronological event history for a complete game."""

    events: List[Dict[str, Any]] = field(default_factory=list)

    def record(
        self,
        turn: int,
        player_id: Optional[str],
        bacterium_id: Optional[str],
        event_type: str,
        data: Dict[str, Any],
    ) -> Dict[str, Any]:

        if not isinstance(turn, int) or isinstance(turn, bool) or turn < 0:
            raise ValueError("Event turn must be a non-negative integer.")

        if not isinstance(event_type, str) or not event_type.strip():
            raise ValueError("Event type cannot be empty.")

        if not isinstance(data, dict):
            raise ValueError("Event data must be a dictionary.")

        event = {
            "event_id": len(self.events) + 1,
            "turn": turn,
            "player_id": player_id,
            "bacterium_id": bacterium_id,
            "event_type": event_type,
            "data": data.copy(),
        }

        self.events.append(event)

        return event

    def get_events(
        self,
        player_id: Optional[str] = None,
        bacterium_id: Optional[str] = None,
        event_type: Optional[str] = None,
        turn: Optional[int] = None,
    ) -> List[Dict[str, Any]]:

        results = self.events

        if player_id is not None:
            results = [
                event for event in results
                if event["player_id"] == player_id
            ]

        if bacterium_id is not None:
            results = [
                event for event in results
                if event["bacterium_id"] == bacterium_id
            ]

        if event_type is not None:
            results = [
                event for event in results
                if event["event_type"] == event_type
            ]

        if turn is not None:
            results = [
                event for event in results
                if event["turn"] == turn
            ]

        return results.copy()

    def get_save_state(self) -> Dict[str, Any]:

        return {
            "events": [
                {
                    **event,
                    "data": event["data"].copy(),
                }
                for event in self.events
            ]
        }

    def load_save_state(self, state: Dict[str, Any]) -> None:

        if not isinstance(state, dict):
            raise ValueError("Invalid game history state.")

        events = state.get("events")

        if not isinstance(events, list):
            raise ValueError("Game history events must be a list.")

        restored_events = []

        for index, event in enumerate(events, start=1):

            if not isinstance(event, dict):
                raise ValueError("Invalid event in game history.")

            required = {
                "event_id",
                "turn",
                "player_id",
                "bacterium_id",
                "event_type",
                "data",
            }

            if not required.issubset(event):
                raise ValueError("Game history event is missing fields.")

            if event["event_id"] != index:
                raise ValueError("Game history event IDs are not sequential.")

            if (
                not isinstance(event["turn"], int)
                or isinstance(event["turn"], bool)
                or event["turn"] < 0
            ):
                raise ValueError("Invalid event turn.")

            if not isinstance(event["event_type"], str) or not event["event_type"]:
                raise ValueError("Invalid event type.")

            if not isinstance(event["data"], dict):
                raise ValueError("Invalid event data.")

            restored_events.append({
                "event_id": index,
                "turn": event["turn"],
                "player_id": event["player_id"],
                "bacterium_id": event["bacterium_id"],
                "event_type": event["event_type"],
                "data": event["data"].copy(),
            })

        self.events = restored_events

    def __len__(self):
        return len(self.events)