
from MapEngine.MapEngine import MapEngine


def main():

    print("\n========== MAP ENGINE TEST ==========\n")

    # Create map engine with reproducible seed.
    map_engine = MapEngine(seed=None)

    # Generate a map.
    board = map_engine.generate_map(tile_count=80)

    print(f"Seed: {map_engine.generator.seed}")
    print(f"Tile count: {len(board)}")
    print(f"Connected: {board.is_connected()}")

    # Environment distribution.
    environment_counts = {}

    for tile in board:

        environment = tile.environment.key

        environment_counts[environment] = (
            environment_counts.get(environment, 0) + 1
        )

    print("\n--- Environment Distribution ---")

    for environment, count in sorted(environment_counts.items()):

        print(f"{environment}: {count}")

    # Tile inspection.
    print("\n--- Tile Inspection ---")

    for tile in list(board)[:5]:

        print(
            f"Coordinate: {tile.coordinate} | "
            f"Environment: {tile.environment.key} | "
            f"Neighbours: {len(tile.neighbours)}"
        )

    # Map state.
    state = map_engine.get_map_state()

    print("\n--- Map State ---")
    print(f"Stored seed: {state['seed']}")
    print(f"Stored tiles: {state['board']['tile_count']}")

    print("\n========== TEST COMPLETE ==========\n")


if __name__ == "__main__":
    main()
