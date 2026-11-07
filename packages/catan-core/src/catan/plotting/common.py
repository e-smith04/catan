from collections.abc import Iterable
from enum import IntEnum

from matplotlib.axes import Axes
from matplotlib.patches import Polygon
from matplotlib.typing import RGBColorType

from catan.grid import Hex
from catan.layout import Point, hex_center, hex_corners
from catan.map import Shape
from catan.plotting import colors

# Drawing shared by the plots, each of which draws on top of the one before:
# a map on its shape, and a board on its map. Colors are in `colors`.


class Layer(IntEnum):
    """Drawing order, bottom to top; matplotlib draws higher zorders on top."""

    HEX = 1
    PORT_LINE = 2
    TOKEN = 3
    TEXT = 4
    # Pieces sit above everything printed on the map.
    ROAD = 5
    BUILDING = 6
    ROBBER = 7


# Inches per hex radius when a plot makes its own figure.
_INCHES_PER_UNIT = 0.5
# Room left round the frame, in hex radii.
_PAD = 0.25


def board_axes(shape: Shape, ax: Axes | None) -> Axes:
    """Return axes framed to fit shape and its sea frame, making them if needed.

    Args:
        shape: Board to fit.
        ax: Axes to use. If None, a new figure sized to the board is made.
    """
    corners = [p for h in shape.hexes + shape.frame for p in hex_corners(h)]
    min_x = min(p.x for p in corners) - _PAD
    max_x = max(p.x for p in corners) + _PAD
    min_y = min(p.y for p in corners) - _PAD
    max_y = max(p.y for p in corners) + _PAD

    if ax is None:
        import matplotlib.pyplot as plt

        width, height = max_x - min_x, max_y - min_y
        _, ax = plt.subplots(
            figsize=(width * _INCHES_PER_UNIT, height * _INCHES_PER_UNIT),
            gridspec_kw={"left": 0, "right": 1, "bottom": 0, "top": 1},
        )
    ax.set_xlim(min_x, max_x)
    # Pixel coordinates grow downwards, so the y axis is flipped.
    ax.set_ylim(max_y, min_y)
    ax.set_aspect("equal")
    ax.set_axis_off()
    return ax


def points_per_unit(ax: Axes) -> float:
    """Return how many points one hex radius spans on ax.

    Text and line widths are in points, so plots scale them by this to keep
    them in proportion to the drawn hexes.
    """
    (min_x, max_x), (max_y, min_y) = ax.get_xlim(), ax.get_ylim()
    box = ax.get_window_extent()
    scale = min(box.width / (max_x - min_x), box.height / (max_y - min_y))
    return scale * 72 / ax.figure.dpi


def hexagon(hex: Hex, fill: RGBColorType, ink: RGBColorType, width: float) -> Polygon:
    """Return a patch drawing hex."""
    return Polygon(
        hex_corners(hex),
        closed=True,
        facecolor=fill,
        edgecolor=ink,
        linewidth=width,
        joinstyle="round",
        zorder=Layer.HEX,
    )


def text(
    ax: Axes,
    at: Point,
    string: str,
    size: float,
    color: RGBColorType,
    *,
    bold: bool = False,
) -> None:
    """Write text centred on a point."""
    ax.text(
        at.x,
        at.y,
        string,
        fontsize=size,
        color=color,
        fontweight="bold" if bold else "normal",
        ha="center",
        va="center",
        zorder=Layer.TEXT,
    )


def label_hexes(ax: Axes, hexes: Iterable[Hex], size: float, dy: float = 0) -> None:
    """Write each hex's q,r coordinates on it.

    Args:
        ax: Axes to write on.
        hexes: Hexes to label.
        size: Font size in points.
        dy: How far below each hex's middle to write, in hex radii.
    """
    for hex in hexes:
        center = hex_center(hex)
        text(ax, Point(center.x, center.y + dy), f"{hex.q},{hex.r}", size, colors.INK)
