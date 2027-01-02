
import unittest

from organisms.bacterium import Bacterium
from organisms.traits import (
    CarbonSource,
    ElectronDonor,
    EnergySource,
    RespirationStrategy,
    MovementStrategy,
    NutritionalStrategy,
    TraitSet,
)
from organisms.trait_factory import TraitFactory


class BacteriumTests(unittest.TestCase):

    def setUp(self):

        nutrition = NutritionalStrategy(
            EnergySource.CHEMOTROPHY,
            CarbonSource.AUTOTROPHY,
            ElectronDonor.LITHOTROPHY,
        )

        self.traits = TraitSet(
            nutritional_strategy=nutrition,
            respiration_strategy=RespirationStrategy.AEROBIC,
            movement_strategy=MovementStrategy.FLAGELLA,
        )

        self.bacterium = Bacterium(
            "B1",
            "Test bacterium",
            50,
            (0, 0),
            self.traits,
        )

    def test_nutritional_strategy_label(self):

        self.assertEqual(
            self.traits.nutritional_strategy.short_name,
            "chemoautolitho",
        )

    def test_atp_can_increase_without_cap(self):

        self.bacterium.adjust_atp(1000)

        self.assertEqual(self.bacterium.atp, 1050)

    def test_atp_reaching_zero_causes_death(self):

        actual_change = self.bacterium.adjust_atp(-60)

        self.assertEqual(actual_change, -50)
        self.assertEqual(self.bacterium.atp, 0)
        self.assertFalse(self.bacterium.alive)
        self.assertEqual(
            self.bacterium.death_reason,
            "ATP depleted",
        )

    def test_dead_bacterium_cannot_move(self):

        self.bacterium.kill("necrosis")

        with self.assertRaises(RuntimeError):
            self.bacterium.move_to((1, 0))

    def test_trait_factory_uses_supplied_profiles(self):

        profiles = [self.traits.nutritional_strategy]

        factory = TraitFactory(profiles, seed=None)

        generated = factory.create_random_traits()

        self.assertEqual(
            generated.nutritional_strategy,
            profiles[0],
        )

        self.assertIsInstance(
            generated.respiration_strategy,
            RespirationStrategy,
        )

        self.assertIsInstance(
            generated.movement_strategy,
            MovementStrategy,
        )


if __name__ == "__main__":
    unittest.main()
