from catan.enums import HexType, Resource
from catan.grid import Edge, Hex
from catan.map import MapComponents, Port, Shape

# Everything here follows the CATAN 6th edition rulebook


def _port(frame: Hex, hex: Hex, resource: Resource | None = None) -> Port:
    return Port(Edge((frame, hex)), resource)


# The 19 hexes row by row from the top, each row west to east.
_HEXES = (
    (Hex(0, -2), Hex(1, -2), Hex(2, -2)),
    (Hex(-1, -1), Hex(0, -1), Hex(1, -1), Hex(2, -1)),
    (Hex(-2, 0), Hex(-1, 0), Hex(0, 0), Hex(1, 0), Hex(2, 0)),
    (Hex(-2, 1), Hex(-1, 1), Hex(0, 1), Hex(1, 1)),
    (Hex(-2, 2), Hex(-1, 2), Hex(0, 2)),
)

BASE_MAP_COMPONENTS = MapComponents(
    shape=Shape(hex for row in _HEXES for hex in row),
    hex_types={
        HexType.HILLS: 3,
        HexType.FOREST: 4,
        HexType.PASTURE: 4,
        HexType.FIELDS: 4,
        HexType.MOUNTAINS: 3,
        HexType.DESERT: 1,
    },
    # Discs A to R.
    discs=(5, 2, 6, 3, 8, 10, 9, 12, 11, 4, 8, 10, 9, 4, 5, 6, 3, 11),
    # The six sea frame pieces as the rulebook shows them assembled, clockwise
    # from the top-left corner, with the ports printed on them. The pieces
    # alternate between two ports and one.
    frame_pieces=(
        (
            _port(Hex(0, -3), Hex(0, -2)),
            _port(Hex(2, -3), Hex(1, -2), Resource.WOOL),
        ),
        (_port(Hex(3, -2), Hex(2, -1)),),
        (
            _port(Hex(3, 0), Hex(2, 0)),
            _port(Hex(1, 2), Hex(1, 1), Resource.BRICK),
        ),
        (_port(Hex(-1, 3), Hex(-1, 2), Resource.WOOD),),
        (
            _port(Hex(-3, 3), Hex(-2, 2)),
            _port(Hex(-3, 1), Hex(-2, 1), Resource.WHEAT),
        ),
        (_port(Hex(-2, -1), Hex(-1, -1), Resource.ORE),),
    ),
)
