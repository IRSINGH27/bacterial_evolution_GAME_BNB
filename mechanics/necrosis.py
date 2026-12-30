
from organisms.bacterium import Bacterium


class NecrosisEngine:

    ATP_DEPLETED = "ATP depleted"
    ATP_OVERLOAD = "ATP overload"

    def __init__(self, max_atp=Bacterium.MAX_ATP):

        if max_atp <= 0:
            raise ValueError("Maximum ATP must be positive.")

        self.max_atp = float(max_atp)

    def evaluate(self, bacterium: Bacterium) -> bool:
        """
        Check ATP survival limits.

        Returns True if the bacterium is alive.
        Returns False if it has died.
        """

        if not bacterium.alive:
            return False

        if bacterium.atp <= 0:

            bacterium.atp = 0.0
            bacterium.kill(self.ATP_DEPLETED)

            return False

        if bacterium.atp > self.max_atp:

            bacterium.kill(self.ATP_OVERLOAD)

            return False

        return True
