from collections.abc import Mapping
from dataclasses import dataclass
from types import MappingProxyType

from catan.enums import HexType
from catan.map.map import Port
from catan.map.shape import Shape

# Hex types that never take a number disc, so never produce.
NO_DISC_HEX_TYPES = frozenset({HexType.DESERT})


@dataclass(frozen=True)
class MapComponents:
    """The pieces a map is built from.

    Attributes:
        shape: The board's hexes and the sea frame around them.
        hex_types: How many hexes of each type there are.
        discs: The number on each number disc, in the A-B-C order printed on
            their backs.
        frame_pieces: The ports printed on each sea frame piece, piece by
            piece clockwise round the board.
    """

    shape: Shape
    hex_types: Mapping[HexType, int]
    discs: tuple[int, ...]
    frame_pieces: tuple[tuple[Port, ...], ...]

    def __post_init__(self) -> None:
        hexes = sum(self.hex_types.values())
        if hexes != len(self.shape.hexes):
            raise ValueError(
                f"hex_types counts {hexes} hexes, but the shape has {len(self.shape.hexes)}"
            )
        numbered = sum(
            n for t, n in self.hex_types.items() if t not in NO_DISC_HEX_TYPES
        )
        if len(self.discs) != numbered:
            raise ValueError(
                f"there are {len(self.discs)} number discs, but {numbered} hexes take one"
            )
        for port in self.ports:
            if not self.shape.borders_frame(port.edge):
                raise ValueError(f"{port} doesn't dock from the frame")
        object.__setattr__(self, "hex_types", MappingProxyType(dict(self.hex_types)))

    @property
    def ports(self) -> tuple[Port, ...]:
        """Return the ports as printed on the frame."""
        return tuple(port for piece in self.frame_pieces for port in piece)
