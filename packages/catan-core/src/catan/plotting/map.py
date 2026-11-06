from matplotlib.axes import Axes
from matplotlib.patches import Circle

from catan.layout import Point, edge_midpoint, hex_center, vertex_position
from catan.map import Map
from catan.plotting import colors
from catan.plotting.common import (
    PORT_LINE_LAYER,
    TOKEN_LAYER,
    hexagon,
    label_hexes,
    points_per_unit,
    text,
)
from catan.plotting.shape import plot_shape

# The rulebook prints these in red, as the likeliest rolls.
_RED_NUMBERS = frozenset({6, 8})


def plot_map(map: Map, ax: Axes | None = None, *, labels: bool = True) -> Axes:
    """Draw a map with matplotlib: its terrain hexes, number discs and ports.

    The map's shape is drawn first with `plot_shape`, then the map's pieces
    on top of it.

    Args:
        map: Map to draw.
        ax: Axes to draw on. If None, a new figure sized to the board is made.
        labels: Whether to print each hex's q,r coordinates.

    Returns:
        The axes drawn on.
    """
    ax = plot_shape(map.shape, ax, labels=False)
    unit = points_per_unit(ax)

    for hex, hex_type in map.hex_types.items():
        ax.add_patch(hexagon(hex, colors.HEX_FILL[hex_type], colors.INK, 0.04 * unit))

    for port in map.ports:
        # Sit the badge on the frame hex, nudged towards the edge it docks onto.
        dock = hex_center(map.shape.frame_side(port.edge))
        mid = edge_midpoint(port.edge)
        badge = Point(dock.x + (mid.x - dock.x) * 0.2, dock.y + (mid.y - dock.y) * 0.2)
        for end in (vertex_position(v) for v in port.edge.vertices()):
            ax.plot(
                [badge.x, end.x],
                [badge.y, end.y],
                color=colors.INK,
                linewidth=0.1 * unit,
                solid_capstyle="round",
                zorder=PORT_LINE_LAYER,
            )
        # A 2:1 port wears its resource's color as a ring.
        ring, ring_width = (
            (colors.RESOURCE_FILL[port.resource], 0.1 * unit)
            if port.resource
            else (colors.INK, 0.04 * unit)
        )
        ax.add_patch(
            Circle(
                badge,
                0.34,
                facecolor=colors.DISC_FILL,
                edgecolor=ring,
                linewidth=ring_width,
                zorder=TOKEN_LAYER,
            )
        )
        text(ax, badge, f"{port.ratio}:1", 0.24 * unit, colors.INK, bold=True)

    for hex, number in map.discs.items():
        center = hex_center(hex)
        ax.add_patch(
            Circle(
                center,
                0.3,
                facecolor=colors.DISC_FILL,
                edgecolor=colors.INK,
                linewidth=0.02 * unit,
                zorder=TOKEN_LAYER,
            )
        )
        ink = colors.RED_INK if number in _RED_NUMBERS else colors.INK
        text(ax, center, str(number), 0.32 * unit, ink, bold=True)

    if labels:
        # With discs in the middle, coordinates move down out of their way.
        label_hexes(ax, map.shape.hexes, 0.2 * unit, dy=0.6)
    return ax
