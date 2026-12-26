from dataclasses import dataclass
from enum import Enum


class EnergySource(Enum):
    PHOTOTROPHY = "phototrophy"
    CHEMOTROPHY = "chemotrophy"


class CarbonSource(Enum):
    AUTOTROPHY = "autotrophy"
    HETEROTROPHY = "heterotrophy"


class ElectronDonor(Enum):
    LITHOTROPHY = "lithotrophy"
    ORGANOTROPHY = "organotrophy"


class RespirationStrategy(Enum):
    AEROBIC = "aerobic"
    ANAEROBIC = "anaerobic"


class MovementStrategy(Enum):
    FLAGELLA = "flagella"
    NON_MOTILE = "non_motile"
    SHAPE_ADVANTAGE = "shape_advantage"


@dataclass(frozen=True)
class NutritionalStrategy:
    """A bacterium's energy, carbon and electron-donor strategy."""

    energy_source: EnergySource
    carbon_source: CarbonSource
    electron_donor: ElectronDonor

    @property
    def short_name(self) -> str:
        energy = "photo" if self.energy_source is EnergySource.PHOTOTROPHY else "chemo"
        carbon = "auto" if self.carbon_source is CarbonSource.AUTOTROPHY else "hetero"
        donor = "litho" if self.electron_donor is ElectronDonor.LITHOTROPHY else "organo"
        return f"{energy}{carbon}{donor}"


@dataclass(frozen=True)
class TraitSet:
    nutritional_strategy: NutritionalStrategy
    respiration_strategy: RespirationStrategy
    movement_strategy: MovementStrategy