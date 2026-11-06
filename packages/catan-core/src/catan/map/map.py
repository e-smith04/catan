from __future__ import annotations

from collections.abc import Iterable, Mapping
from dataclasses import dataclass
from types import MappingProxyType
from typing import TYPE_CHECKING

from catan.enums import HexType, Resource
from catan.grid import Edge, Hex, Vertex
from catan.map.shape import Shape

if TYPE_CHECKING:
    from matplotlib.axes import Axes


@dataclass(frozen=True, slots=True)
class Port:
    """A port on a frame hex, docking onto one edge of the board.

    Settlements at either end of the edge can trade here.

    Attributes:
        edge: Edge between the port's frame hex and the hex it serves.
        resource: Resource traded 2:1, or None for a generic 3:1 port.
    """

    edge: Edge
    resource: Resource | None = None

    @property
    def ratio(self) -> int:
        """Return how many cards are given for one in return."""
        return 3 if self.resource is None else 2


class Map:
    """The fixed contents of a board: terrain hexes, number discs and ports.

    A map is set up once per game and never changes; pieces played on it
    live on `Board`. It says only what lies where; what a hex produces when
    its number is rolled is up to the game's rules.

    Attributes:
        shape: The board's hexes, and the frame around them.
        hex_types: Type of the terrain hex at each hex, sorted by hex.
        discs: Number on the disc lying on each hex that has one, sorted by
            hex. A hex without a disc never produces.
        ports: Ports on the frame, sorted by edge.
    """

    def __init__(
        self,
        hex_types: Mapping[Hex, HexType],
        discs: Mapping[Hex, int],
        ports: Iterable[Port] = (),
    ) -> None:
        """Build and validate a map.

        Args:
            hex_types: Type of the terrain hex at every hex; their hexes are
                the board's shape.
            discs: Number disc on each hex that has one.
            ports: Ports, at most one per frame hex.

        Raises:
            ValueError: If there are no hexes, a disc lies off the board, or a
                port doesn't dock from the frame, shares a frame hex with
                another port, or shares a vertex with one.
        """
        for hex in discs:
            if hex not in hex_types:
                raise ValueError(f"a number disc lies on {hex}, off the board")

        self.shape = Shape(hex_types)
        self.hex_types = MappingProxyType(dict(sorted(hex_types.items())))
        self.discs = MappingProxyType(dict(sorted(discs.items())))
        self.ports = tuple(sorted(ports, key=lambda p: p.edge))

        self._port_at: dict[Vertex, Port] = {}
        docked: dict[Hex, Port] = {}
        for port in self.ports:
            dock = self.shape.frame_side(port.edge)
            if dock in docked:
                raise ValueError(f"{port} shares a frame hex with {docked[dock]}")
            docked[dock] = port
            for vertex in port.edge.vertices():
                if vertex in self._port_at:
                    raise ValueError(
                        f"{port} shares a vertex with {self._port_at[vertex]}"
                    )
                self._port_at[vertex] = port

    def hexes_rolling(self, total: int) -> tuple[Hex, ...]:
        """Return the hexes whose number disc is total, sorted."""
        return tuple(h for h, number in self.discs.items() if number == total)

    def port_at(self, vertex: Vertex) -> Port | None:
        """Return the port reachable from vertex, if any."""
        return self._port_at.get(vertex)

    def plot(self, ax: Axes | None = None, *, labels: bool = True) -> Axes:
        """Draw this map with matplotlib.

        Args:
            ax: Axes to draw on. If None, a new figure sized to the board is made.
            labels: Whether to print each hex's q,r coordinates.

        Returns:
            The axes drawn on.
        """
        from catan.plotting import plot_map

        return plot_map(self, ax, labels=labels)
