from abc import ABC, abstractmethod
from dataclasses import dataclass

from catan.enums import HexType
from catan.grid import Hex
from catan.map import Map, MapComponents


class RobberStart(ABC):
    """A variant's rule for where the robber starts on a newly set up map."""

    @abstractmethod
    def check(self, components: MapComponents) -> None:
        """Check that every map built from components has a hex to start on.

        Raises:
            ValueError: If a map built from components could have none.
        """

    @abstractmethod
    def __call__(self, map: Map) -> Hex:
        """Return the hex the robber starts on."""


@dataclass(frozen=True)
class OnHexType(RobberStart):
    """Start the robber on a hex of one type; the first, if there are several.

    Attributes:
        hex_type: Type of hex to start on.
    """

    hex_type: HexType

    def check(self, components: MapComponents) -> None:
        if not components.hex_types.get(self.hex_type):
            raise ValueError(f"the robber starts on {self.hex_type}, but there is none")

    def __call__(self, map: Map) -> Hex:
        return next(h for h, t in map.hex_types.items() if t is self.hex_type)
