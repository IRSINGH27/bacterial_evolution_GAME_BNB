
# --------------------------------------------------
# TRAIT AND VALUE SERIALIZATION
# --------------------------------------------------

def serialize_traits(traits):

    nutritional = traits.nutritional_strategy

    return {
        "energy_source": nutritional.energy_source.name,
        "carbon_source": nutritional.carbon_source.name,
        "electron_donor": nutritional.electron_donor.name,
        "respiration_strategy": traits.respiration_strategy.name,
        "movement_strategy": traits.movement_strategy.name,
    }


def serialize_history_value(value):

    if hasattr(value, "name") and hasattr(value, "value"):
        return value.name

    if isinstance(value, tuple):
        return [
            serialize_history_value(item)
            for item in value
        ]

    if isinstance(value, list):
        return [
            serialize_history_value(item)
            for item in value
        ]

    if isinstance(value, dict):
        return {
            str(key): serialize_history_value(item)
            for key, item in value.items()
        }

    if isinstance(value, (str, int, float, bool)) or value is None:
        return value

    return str(value)


# --------------------------------------------------
# DEATH RECORDING
# --------------------------------------------------

def record_death_if_needed(history, player, turn):

    bacterium = player.bacterium

    if bacterium.alive:
        return

    existing_death = history.get_events(
        bacterium_id=bacterium.bacterium_id,
        event_type="death",
    )

    if existing_death:
        return

    history.record(
        turn=turn,
        player_id=player.player_id,
        bacterium_id=bacterium.bacterium_id,
        event_type="death",
        data={
            "reason": bacterium.death_reason,
            "atp": bacterium.atp,
            "location": list(bacterium.location),
            "generation": bacterium.generation,
        },
    )


# --------------------------------------------------
# ENVIRONMENTAL EVENT RECORDING
# --------------------------------------------------

def record_environmental_event(
    history,
    player,
    round_number,
    event,
    atp_before,
    atp_after,
    environment,
):

    if event is None:
        return

    history.record(
        turn=round_number,
        player_id=player.player_id,
        bacterium_id=player.bacterium.bacterium_id,
        event_type="atp_change",
        data={
            "cause": "environment",
            "environment": environment.name,
            "before": atp_before,
            "change": atp_after - atp_before,
            "after": atp_after,
            "fitness": event.trait_fitness,
            "total_fitness": event.total_fitness,
            "multiplier": event.multiplier,
            "atp_adjustment": event.atp_adjustment,
        },
    )


# --------------------------------------------------
# MOVEMENT, ATP, TRANSITIONS AND MUTATIONS
# --------------------------------------------------

def record_movement_events(
    history,
    player,
    round_number,
    event,
    atp_before,
    atp_after,
):

    bacterium = player.bacterium

    history.record(
        turn=round_number,
        player_id=player.player_id,
        bacterium_id=bacterium.bacterium_id,
        event_type="movement",
        data={
            "action": event.action,
            "strategy": serialize_history_value(event.strategy),
            "start": list(event.start),
            "end": list(event.end),
            "moved": event.moved,
            "direction": serialize_history_value(event.direction),
            "movement_steps": serialize_history_value(
                event.movement_steps
            ),
            "details": serialize_history_value(event.details),
        },
    )

    # ----------------------------------------------
    # MOVEMENT ATP
    # ----------------------------------------------

    if atp_after != atp_before:

        history.record(
            turn=round_number,
            player_id=player.player_id,
            bacterium_id=bacterium.bacterium_id,
            event_type="atp_change",
            data={
                "cause": "movement",
                "before": atp_before,
                "change": atp_after - atp_before,
                "after": atp_after,
                "movement_atp_spent": event.atp_spent,
            },
        )

    # ----------------------------------------------
    # ENVIRONMENT TRANSITIONS
    # ----------------------------------------------

    for step in event.movement_steps:

        from_environment = step.get("from_environment")
        to_environment = step.get("to_environment")

        if (
            from_environment is not None
            and to_environment is not None
            and from_environment != to_environment
        ):

            history.record(
                turn=round_number,
                player_id=player.player_id,
                bacterium_id=bacterium.bacterium_id,
                event_type="environment_transition",
                data={
                    "from": from_environment,
                    "to": to_environment,
                    "from_location": step.get("from"),
                    "to_location": step.get("to"),
                    "direction": step.get("direction"),
                },
            )

    # ----------------------------------------------
    # MUTATIONS
    # ----------------------------------------------

    for mutation_event in event.mutation_results:

        mutation_data = {
            "magnitude": mutation_event.magnitude,
            "affected_categories": (
                mutation_event.affected_categories.copy()
            ),
            "changed_categories": (
                mutation_event.changed_categories.copy()
            ),
            "details": serialize_history_value(
                mutation_event.details
            ),
            "old_traits": serialize_traits(
                mutation_event.old_traits
            ),
            "new_traits": serialize_traits(
                mutation_event.new_traits
            ),
            "actual_trait_changes": (
                mutation_event.actual_trait_changes
            ),
            "had_actual_change": (
                mutation_event.had_actual_change
            ),
        }

        history.record(
            turn=mutation_event.turn,
            player_id=player.player_id,
            bacterium_id=bacterium.bacterium_id,
            event_type="mutation",
            data=mutation_data,
        )
