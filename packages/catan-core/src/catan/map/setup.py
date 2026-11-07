import random
from dataclasses import replace

from catan.grid import Direction, Hex
from catan.map.components import NO_DISC_HEX_TYPES, MapComponents
from catan.map.map import Map, Port
from catan.map.shape import Shape

_DEFAULT_RNG = random.Random()

# The steps round one ring of the board, counterclockwise from its
# north-east corner.
_RING_STEPS = (
    Direction.WEST,
    Direction.SOUTH_WEST,
    Direction.SOUTH_EAST,
    Direction.EAST,
    Direction.NORTH_EAST,
    Direction.NORTH_WEST,
)


def setup_map(
    components: MapComponents,
    rng: random.Random | None = None,
    *,
    shuffle_frame: bool = True,
    balanced: bool = False,
) -> Map:
    """Set up a map with the hexes placed at random.

    Args:
        components: Pieces to build the map from.
        rng: Source of randomness; pass a seeded `random.Random` for a
            reproducible map.
        shuffle_frame: Whether to shuffle the sea frame pieces round the
            board; otherwise they are assembled as printed, so the ports stay
            in place.
        balanced: Whether to lay the number discs as the rulebook does: in
            A-B-C order counterclockwise, starting in a random corner and
            spiralling inwards, skipping hexes that take no disc. Otherwise
            the discs are placed at random.

    Raises:
        ValueError: If shuffle_frame is set but the board isn't framed by six
            pieces round a board that looks the same turned a sixth, or
            balanced is set but the board isn't a hexagon.
    """
    rng = rng or _DEFAULT_RNG

    if shuffle_frame:
        hexes = set(components.shape.hexes)
        if len(components.frame_pieces) != 6 or {h.rotated() for h in hexes} != hexes:
            raise ValueError("only six frame pieces round a hexagon can be shuffled")
        ports = _shuffle_frame(components.frame_pieces, rng)
    else:
        ports = components.ports

    types = [t for t, n in components.hex_types.items() for _ in range(n)]
    rng.shuffle(types)
    hex_types = dict(zip(components.shape.hexes, types, strict=True))

    if balanced:
        order = _disc_order(components.shape, corner=rng.randrange(6))
        numbers = list(components.discs)
    else:
        order = list(components.shape.hexes)
        numbers = rng.sample(components.discs, len(components.discs))
    numbered = [h for h in order if hex_types[h] not in NO_DISC_HEX_TYPES]
    discs = dict(zip(numbered, numbers, strict=True))
    return Map(hex_types, discs, ports)


def _disc_order(shape: Shape, corner: int = 0) -> list[Hex]:
    """Return the hexes of a hexagonal board in the order discs are laid.

    The order runs counterclockwise round the outer ring from a corner, then
    round each ring inside it from the matching corner, ending in the middle.

    Args:
        shape: Board to lay discs on; it must be a hexagon centred on (0, 0).
        corner: Corner to start from, counted clockwise from the north-east.

    Raises:
        ValueError: If shape isn't a hexagon centred on (0, 0).
    """
    radius = max(max(abs(h.q), abs(h.r), abs(h.s)) for h in shape.hexes)
    order = []
    for ring in range(radius, 0, -1):
        hex = Hex(ring, -ring)
        for step in _RING_STEPS:
            for _ in range(ring):
                order.append(hex)
                hex = hex.neighbor(step)
    order.append(Hex(0, 0))
    order = [h.rotated(corner) for h in order]
    if sorted(order) != list(shape.hexes):
        raise ValueError("number discs are laid in a spiral only on a hexagon")
    return order


def _shuffle_frame(
    pieces: tuple[tuple[Port, ...], ...], rng: random.Random
) -> list[Port]:
    """Shuffle six sea frame pieces round the board, with their ports."""
    # A piece moved k sides round lands where it would if the frame were
    # rotated by k sixths of a turn.
    order = rng.sample(range(len(pieces)), len(pieces))
    return [
        replace(port, edge=port.edge.rotated(side - source))
        for side, source in enumerate(order)
        for port in pieces[source]
    ]
