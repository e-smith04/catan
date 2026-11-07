from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass
from types import MappingProxyType
from typing import TYPE_CHECKING

from catan.enums import BuildingType, Color
from catan.grid import Edge, Hex, Vertex
from catan.map import Map, Port

if TYPE_CHECKING:
    from matplotlib.axes import Axes


@dataclass(frozen=True, slots=True)
class Building:
    """A settlement or city owned by a player.

    Attributes:
        color: Owner's color.
        type: Settlement or city.
    """

    color: Color
    type: BuildingType


class Board:
    """A map plus everything played on it: buildings, roads and the robber.

    The board knows where pieces may go, not whether a player may place one
    right now; turns, costs and piece limits belong to the game's handlers
    and rules.
    """

    def __init__(self, map: Map, robber: Hex | None = None) -> None:
        """Set up an empty board.

        Args:
            map: Fixed contents to play on.
            robber: Hex the robber starts on, or None to leave it off the
                board until it is first moved.

        Raises:
            ValueError: If robber is not on the board.
        """
        if robber is not None and robber not in map.hex_types:
            raise ValueError(f"{robber} is not on the board")

        self._map = map
        self._robber = robber
        self._buildings: dict[Vertex, Building] = {}
        self._roads: dict[Edge, Color] = {}

    @property
    def map(self) -> Map:
        """Return the hex types, number discs and ports underneath the pieces."""
        return self._map

    @property
    def robber(self) -> Hex | None:
        """Return the hex the robber stands on, or None while it is off the board."""
        return self._robber

    @property
    def buildings(self) -> Mapping[Vertex, Building]:
        """Return the building on each occupied vertex, read-only."""
        return MappingProxyType(self._buildings)

    @property
    def roads(self) -> Mapping[Edge, Color]:
        """Return the owner of each road by edge, read-only."""
        return MappingProxyType(self._roads)

    def settlement_spots(
        self, color: Color, *, setup: bool = False
    ) -> frozenset[Vertex]:
        """Return the vertices where color may place a settlement.

        Args:
            color: Player placing.
            setup: Whether this is an opening placement, which needs no road.
        """
        shape = self._map.shape
        return frozenset(
            v
            for v in shape.vertices
            if v not in self._buildings
            # No settlement may sit one edge from another.
            and not any(e.other_vertex(v) in self._buildings for e in shape.edges_at(v))
            and (setup or any(self._roads.get(e) == color for e in shape.edges_at(v)))
        )

    def city_spots(self, color: Color) -> frozenset[Vertex]:
        """Return the vertices where color has a settlement to upgrade."""
        settlement = Building(color, BuildingType.SETTLEMENT)
        return frozenset(v for v, b in self._buildings.items() if b == settlement)

    def road_spots(self, color: Color) -> frozenset[Edge]:
        """Return the empty edges connected to color's roads or buildings."""
        return frozenset(
            e
            for e in self._map.shape.edges
            if e not in self._roads and self._reaches(e, color)
        )

    def robber_spots(self) -> frozenset[Hex]:
        """Return the hexes the robber may move to."""
        return frozenset(h for h in self._map.shape.hexes if h != self._robber)

    def place_settlement(
        self, vertex: Vertex, color: Color, *, setup: bool = False
    ) -> None:
        """Place a settlement for color at vertex.

        Raises:
            ValueError: If vertex is not in `settlement_spots`.
        """
        if vertex not in self.settlement_spots(color, setup=setup):
            raise ValueError(f"{color} can't settle at {vertex}")
        self._buildings[vertex] = Building(color, BuildingType.SETTLEMENT)

    def place_city(self, vertex: Vertex, color: Color) -> None:
        """Upgrade color's settlement at vertex to a city.

        Raises:
            ValueError: If vertex is not in `city_spots`.
        """
        if vertex not in self.city_spots(color):
            raise ValueError(f"{color} has no settlement at {vertex}")
        self._buildings[vertex] = Building(color, BuildingType.CITY)

    def place_road(self, edge: Edge, color: Color) -> None:
        """Place a road for color on edge.

        Raises:
            ValueError: If edge is not in `road_spots`.
        """
        if edge not in self.road_spots(color):
            raise ValueError(f"{color} can't build a road on {edge}")
        self._roads[edge] = color

    def move_robber(self, hex: Hex) -> None:
        """Move the robber to hex.

        Raises:
            ValueError: If hex is not in `robber_spots`.
        """
        if hex not in self.robber_spots():
            raise ValueError(f"the robber can't move to {hex}")
        self._robber = hex

    def count(self, color: Color, building_type: BuildingType) -> int:
        """Return how many buildings of building_type color has on the board."""
        building = Building(color, building_type)
        return sum(b == building for b in self._buildings.values())

    def colors_at(self, hex: Hex) -> frozenset[Color]:
        """Return the players with a building on hex; robbery victims."""
        return frozenset(
            b.color for v in hex.vertices() if (b := self._buildings.get(v))
        )

    def ports_of(self, color: Color) -> tuple[Port, ...]:
        """Return the ports color can trade at, sorted by edge."""
        ports = {
            port
            for v, b in self._buildings.items()
            if b.color == color and (port := self._map.port_at(v))
        }
        return tuple(sorted(ports, key=lambda p: p.edge))

    def route_length(self, color: Color) -> int:
        """Return the number of roads in color's longest continuous route.

        An opponent's building breaks a route where it stands.
        """
        roads = {e for e, c in self._roads.items() if c == color}
        shape = self._map.shape

        def walk(vertex: Vertex, used: frozenset[Edge]) -> int:
            building = self._buildings.get(vertex)
            if used and building and building.color != color:
                return 0
            return max(
                (
                    1 + walk(e.other_vertex(vertex), used | {e})
                    for e in shape.edges_at(vertex)
                    if e in roads and e not in used
                ),
                default=0,
            )

        return max(
            (walk(v, frozenset()) for e in roads for v in e.vertices()), default=0
        )

    def copy(self) -> Board:
        """Return a board with the same pieces, which can change independently.

        The map is shared rather than copied, as it never changes.
        """
        board = Board(self._map, self._robber)
        board._buildings = dict(self._buildings)
        board._roads = dict(self._roads)
        return board

    def plot(self, ax: Axes | None = None, *, labels: bool = True) -> Axes:
        """Draw this board with matplotlib.

        Args:
            ax: Axes to draw on. If None, a new figure sized to the board is made.
            labels: Whether to print each hex's q,r coordinates.

        Returns:
            The axes drawn on.
        """
        from catan.plotting import plot_board

        return plot_board(self, ax, labels=labels)

    def _reaches(self, edge: Edge, color: Color) -> bool:
        """Return whether edge touches color's network at either end."""
        for vertex in edge.vertices():
            building = self._buildings.get(vertex)
            if building and building.color == color:
                return True
            # An opponent's building cuts the road network at this end.
            if not building and any(
                self._roads.get(e) == color
                for e in self._map.shape.edges_at(vertex)
                if e != edge
            ):
                return True
        return False
