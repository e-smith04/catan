from matplotlib.axes import Axes
from matplotlib.patches import Circle, Ellipse, Polygon

from catan.board import Board
from catan.enums import BuildingType
from catan.layout import Point, hex_center, vertex_position
from catan.plotting import colors
from catan.plotting.common import (
    Layer,
    points_per_unit,
)
from catan.plotting.map import plot_map

# Building outlines around their vertex, in hex radii, y pointing down.
_SETTLEMENT = ((-0.2, 0.2), (0.2, 0.2), (0.2, -0.05), (0, -0.22), (-0.2, -0.05))
_CITY = (
    (-0.3, 0.2),
    (0.3, 0.2),
    (0.3, -0.05),
    (0.02, -0.05),
    (0.02, -0.15),
    (-0.14, -0.3),
    (-0.3, -0.15),
)
_OUTLINES = {BuildingType.SETTLEMENT: _SETTLEMENT, BuildingType.CITY: _CITY}

# How much of each end of an edge a road leaves clear for buildings.
_ROAD_GAP = 0.18
# Where the robber stands, from its hex's center: beside the number disc.
_ROBBER_OFFSET = Point(0.55, 0.0)


def plot_board(board: Board, ax: Axes | None = None, *, labels: bool = True) -> Axes:
    """Draw a board with matplotlib: its map, then the roads, buildings and robber.

    The map is drawn first with `plot_map`, then the pieces on top of it in
    their owners' colors.

    Args:
        board: Board to draw.
        ax: Axes to draw on. If None, a new figure sized to the board is made.
        labels: Whether to print each hex's q,r coordinates.

    Returns:
        The axes drawn on.
    """
    ax = plot_map(board.map, ax, labels=labels)
    unit = points_per_unit(ax)

    for edge, color in board.roads.items():
        a, b = (vertex_position(v) for v in edge.vertices())
        start = Point(a.x + (b.x - a.x) * _ROAD_GAP, a.y + (b.y - a.y) * _ROAD_GAP)
        end = Point(b.x + (a.x - b.x) * _ROAD_GAP, b.y + (a.y - b.y) * _ROAD_GAP)
        # A wide ink stroke under a narrower colored one gives the road an edge.
        for ink, width in ((colors.INK, 0.2), (colors.PLAYER_FILL[color], 0.13)):
            ax.plot(
                [start.x, end.x],
                [start.y, end.y],
                color=ink,
                linewidth=width * unit,
                solid_capstyle="butt",
                zorder=Layer.ROAD,
            )

    for vertex, building in board.buildings.items():
        at = vertex_position(vertex)
        ax.add_patch(
            Polygon(
                [(at.x + x, at.y + y) for x, y in _OUTLINES[building.type]],
                closed=True,
                facecolor=colors.PLAYER_FILL[building.color],
                edgecolor=colors.INK,
                linewidth=0.03 * unit,
                joinstyle="round",
                zorder=Layer.BUILDING,
            )
        )

    if board.robber is not None:
        center = hex_center(board.robber)
        at = Point(center.x + _ROBBER_OFFSET.x, center.y + _ROBBER_OFFSET.y)
        ax.add_patch(
            Ellipse(
                (at.x, at.y + 0.1),
                0.32,
                0.46,
                facecolor=colors.ROBBER_FILL,
                edgecolor=colors.INK,
                linewidth=0.02 * unit,
                zorder=Layer.ROBBER,
            )
        )
        ax.add_patch(
            Circle(
                (at.x, at.y - 0.2),
                0.12,
                facecolor=colors.ROBBER_FILL,
                edgecolor=colors.INK,
                linewidth=0.02 * unit,
                zorder=Layer.ROBBER,
            )
        )
    return ax
