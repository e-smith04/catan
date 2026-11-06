from matplotlib.axes import Axes

from catan.map import Shape
from catan.plotting import colors
from catan.plotting.common import (
    board_axes,
    hexagon,
    label_hexes,
    points_per_unit,
)


def plot_shape(shape: Shape, ax: Axes | None = None, *, labels: bool = True) -> Axes:
    """Draw a shape with matplotlib: blank hexes inside their sea frame.

    Hexes are drawn pointy-top with a radius of one data unit, at the
    positions `catan.layout` gives them, so other plots in those
    coordinates line up with the board.

    Args:
        shape: Shape to draw.
        ax: Axes to draw on. If None, a new figure sized to the board is made.
        labels: Whether to print each hex's q,r coordinates.

    Returns:
        The axes drawn on.
    """
    ax = board_axes(shape, ax)
    unit = points_per_unit(ax)
    for hex in shape.frame:
        ax.add_patch(hexagon(hex, colors.FRAME_FILL, colors.FRAME_INK, 0.03 * unit))
    for hex in shape.hexes:
        ax.add_patch(hexagon(hex, colors.BLANK_FILL, colors.INK, 0.04 * unit))
    if labels:
        label_hexes(ax, shape.hexes, 0.3 * unit)
    return ax
