from __future__ import annotations

from collections.abc import Iterable
from typing import TYPE_CHECKING

from catan.grid import Edge, Hex, Vertex

if TYPE_CHECKING:
    from matplotlib.axes import Axes


class Shape:
    """The hexes of a board, the frame around them, and the vertices and edges between.

    The hexes may take any form, including separate groups with gaps between
    them. The frame is every hex bordering the board without being part of
    it; ports dock from there. Vertices and edges belong to the shape only
    if they touch one of its hexes. Collections are sorted so that iteration
    order is stable, which keeps seeded generation reproducible.

    Attributes:
        hexes: Hexes of the board.
        frame: Hexes bordering the board, outside it.
        vertices: Vertices touching at least one hex of the board.
        edges: Edges bordering at least one hex of the board.
    """

    def __init__(self, hexes: Iterable[Hex]) -> None:
        """Build a shape from its hexes.

        Raises:
            ValueError: If no hexes are given.
        """
        board = frozenset(hexes)
        if not board:
            raise ValueError("a shape needs at least one hex")

        self.hexes = tuple(sorted(board))
        self.frame = tuple(sorted({n for h in board for n in h.neighbors()} - board))
        self.vertices = tuple(sorted({v for h in board for v in h.vertices()}))
        self.edges = tuple(sorted({e for h in board for e in h.edges()}))

        self._board = board
        edge_set = frozenset(self.edges)
        self._edges_at = {
            v: tuple(e for e in v.edges() if e in edge_set) for v in self.vertices
        }

    def borders_frame(self, edge: Edge) -> bool:
        """Return whether edge lies between the board and the frame; ports dock onto these."""
        return sum(h in self._board for h in edge.hexes) == 1

    def frame_side(self, edge: Edge) -> Hex:
        """Return the frame hex beside an edge on the board's rim.

        Raises:
            ValueError: If edge does not border the frame.
        """
        if not self.borders_frame(edge):
            raise ValueError(f"{edge} does not border the frame")
        return next(h for h in edge.hexes if h not in self._board)

    def hexes_at(self, vertex: Vertex) -> tuple[Hex, ...]:
        """Return the board's hexes touching vertex."""
        return tuple(h for h in vertex.hexes if h in self._board)

    def edges_at(self, vertex: Vertex) -> tuple[Edge, ...]:
        """Return the edges of this shape that end at vertex.

        Raises:
            KeyError: If vertex is not on this shape.
        """
        return self._edges_at[vertex]

    def plot(self, ax: Axes | None = None, *, labels: bool = True) -> Axes:
        """Draw this shape with matplotlib.

        Args:
            ax: Axes to draw on. If None, a new figure sized to the board is made.
            labels: Whether to print each hex's q,r coordinates.

        Returns:
            The axes drawn on.
        """
        from catan.plotting import plot_shape

        return plot_shape(self, ax, labels=labels)
