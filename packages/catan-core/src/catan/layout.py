import math
from typing import NamedTuple

from catan.grid import Edge, Hex, Vertex

_SQRT3 = math.sqrt(3)

# Positions are measured in hex radii: every hex is drawn pointy-top with
# a distance of 1 from its center to each corner.


class Point(NamedTuple):
    """A position on the drawn board.

    Attributes:
        x: Distance rightwards.
        y: Distance downwards, as on a screen.
    """

    x: float
    y: float


def hex_center(hex: Hex) -> Point:
    """Return the center of hex, drawn pointy-top."""
    return Point(_SQRT3 * (hex.q + hex.r / 2), 1.5 * hex.r)


def hex_corners(hex: Hex) -> list[Point]:
    """Return the six corners of hex, clockwise from the top-right."""
    center = hex_center(hex)
    angles = (math.radians(60 * i - 30) for i in range(6))
    return [Point(center.x + math.cos(a), center.y + math.sin(a)) for a in angles]


def vertex_position(vertex: Vertex) -> Point:
    """Return the position of vertex: the centroid of its three hexes."""
    centers = [hex_center(h) for h in vertex.hexes]
    return Point(sum(c.x for c in centers) / 3, sum(c.y for c in centers) / 3)


def edge_midpoint(edge: Edge) -> Point:
    """Return the midpoint of edge: halfway between its two hexes."""
    a, b = (hex_center(h) for h in edge.hexes)
    return Point((a.x + b.x) / 2, (a.y + b.y) / 2)
