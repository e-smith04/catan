from __future__ import annotations

from dataclasses import dataclass
from enum import Enum
from functools import cache
from itertools import combinations


class Direction(Enum):
    """One of the six directions from a hex to a neighbor.

    Members are ordered clockwise as the board is drawn, starting from
    north-east, so rotating a step one sixth of a turn with `Hex.rotated`
    gives the step for the next member. Each value is the (q, r) offset of
    one step.
    """

    NORTH_EAST = (1, -1)
    EAST = (1, 0)
    SOUTH_EAST = (0, 1)
    SOUTH_WEST = (-1, 1)
    WEST = (-1, 0)
    NORTH_WEST = (0, -1)


@dataclass(frozen=True, order=True, slots=True)
class Hex:
    """A hexagon on an infinite grid, in axial coordinates.

    Follows the cube-coordinate convention q + r + s = 0, with s derived from
    the other two. See https://www.redblobgames.com/grids/hexagons/.

    Attributes:
        q: Position along the q axis.
        r: Position along the r axis.
    """

    q: int
    r: int

    @property
    def s(self) -> int:
        """Return the third cube coordinate, -q - r."""
        return -self.q - self.r

    def rotated(self, steps: int = 1) -> Hex:
        """Return this hex rotated clockwise about the origin.

        Args:
            steps: Number of sixths of a turn; negative rotates counterclockwise.
        """
        q, r, s = self.q, self.r, self.s
        for _ in range(steps % 6):
            q, r, s = -r, -s, -q
        return Hex(q, r)

    def neighbor(self, direction: Direction) -> Hex:
        """Return the adjacent hex in direction."""
        dq, dr = direction.value
        return Hex(self.q + dq, self.r + dr)

    def neighbors(self) -> tuple[Hex, ...]:
        """Return the six adjacent hexes, in `Direction` order."""
        return tuple(self.neighbor(d) for d in Direction)

    def vertices(self) -> tuple[Vertex, ...]:
        """Return the six corners of this hex, clockwise from the top-right.

        Corner i is shared with the neighbors in directions i and i + 1, so
        the first lies between the north-east and east neighbors.
        """
        return _hex_vertices(self)

    def edges(self) -> tuple[Edge, ...]:
        """Return the six sides of this hex, in `Direction` order."""
        return tuple(Edge((self, n)) for n in self.neighbors())


@dataclass(frozen=True, order=True, slots=True)
class Vertex:
    """A corner where three hexes meet.

    A vertex is identified by its surrounding hexes, so it has one
    representation no matter which hex it is reached from. The hexes may be
    given in any order; construction raises `ValueError` unless they are
    mutually adjacent.

    Attributes:
        hexes: The three surrounding hexes, sorted.
    """

    hexes: tuple[Hex, Hex, Hex]

    def __post_init__(self) -> None:
        hexes = tuple(sorted(self.hexes))
        if len(hexes) != 3 or any(
            b not in a.neighbors() for a, b in combinations(hexes, 2)
        ):
            raise ValueError(
                f"a vertex needs three mutually adjacent hexes, got {hexes}"
            )
        object.__setattr__(self, "hexes", hexes)

    def edges(self) -> tuple[Edge, ...]:
        """Return the three edges that end at this vertex."""
        return _vertex_edges(self)


@dataclass(frozen=True, order=True, slots=True)
class Edge:
    """A side shared by two adjacent hexes.

    An edge is identified by the hexes on either side of it, so it has one
    representation no matter which hex it is reached from. The hexes may be
    given in any order; construction raises `ValueError` unless they are
    adjacent.

    Attributes:
        hexes: The two hexes on either side, sorted.
    """

    hexes: tuple[Hex, Hex]

    def __post_init__(self) -> None:
        hexes = tuple(sorted(self.hexes))
        if len(hexes) != 2 or hexes[1] not in hexes[0].neighbors():
            raise ValueError(f"an edge needs two adjacent hexes, got {hexes}")
        object.__setattr__(self, "hexes", hexes)

    def rotated(self, steps: int = 1) -> Edge:
        """Return this edge rotated clockwise about the origin.

        Args:
            steps: Number of sixths of a turn; negative rotates counterclockwise.
        """
        a, b = self.hexes
        return Edge((a.rotated(steps), b.rotated(steps)))

    def vertices(self) -> tuple[Vertex, Vertex]:
        """Return the two vertices at the ends of this edge, sorted."""
        return _edge_vertices(self)

    def other_vertex(self, vertex: Vertex) -> Vertex:
        """Return the end of this edge opposite vertex.

        Raises:
            ValueError: If vertex is not an end of this edge.
        """
        first, second = self.vertices()
        if vertex == first:
            return second
        if vertex == second:
            return first
        raise ValueError(f"{vertex} is not an end of {self}")


# Coordinates are immutable, so their relationships can be worked out once.
# These lookups sit under every rule check; caching them keeps games fast.


@cache
def _hex_vertices(hex: Hex) -> tuple[Vertex, ...]:
    n = hex.neighbors()
    # Pair each neighbor with the next one round; each pair meets this hex at a corner.
    return tuple(Vertex((hex, a, b)) for a, b in zip(n, n[1:] + n[:1], strict=True))


@cache
def _vertex_edges(vertex: Vertex) -> tuple[Edge, ...]:
    return tuple(Edge(pair) for pair in combinations(vertex.hexes, 2))


@cache
def _edge_vertices(edge: Edge) -> tuple[Vertex, Vertex]:
    a, b = edge.hexes
    # The ends of an edge are where its two hexes meet their two shared neighbors.
    c, d = sorted(set(a.neighbors()) & set(b.neighbors()))
    return Vertex((a, b, c)), Vertex((a, b, d))
