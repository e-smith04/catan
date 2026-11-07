from __future__ import annotations

from collections import Counter, defaultdict
from collections.abc import Mapping
from typing import TYPE_CHECKING

from catan.enums import Color, Resource
from catan.grid import Vertex

if TYPE_CHECKING:
    from catan.game.state import GameState


def pay(state: GameState, color: Color, cost: Mapping[Resource, int]) -> None:
    """Move cost from color's hand to the supply."""
    state.player(color).hand.subtract(cost)
    state.supply.update(cost)


def production(state: GameState, total: int) -> dict[Color, Counter[Resource]]:
    """Return the resource cards each player collects when total is rolled.

    Each building beside a hex whose number disc is total collects that hex's
    resource, as many cards as its rules' `production`. The hex under the robber
    produces nothing, and the cards left in the supply are not considered.
    """
    board, rules = state.board, state.rules
    buildings = board.buildings
    gains: defaultdict[Color, Counter[Resource]] = defaultdict(Counter)
    for hex in board.map.hexes_rolling(total):
        resource = rules.hex_resources.get(board.map.hex_types[hex])
        if hex == board.robber or resource is None:
            continue
        for vertex in hex.vertices():
            if building := buildings.get(vertex):
                gains[building.color][resource] += rules.building(
                    building.type
                ).production
    return dict(gains)


def starting_resources(state: GameState, vertex: Vertex) -> Counter[Resource]:
    """Return the resource cards a second starting settlement at vertex collects.

    It collects one card from each hex it touches.
    """
    map, hex_resources = state.board.map, state.rules.hex_resources
    return Counter(
        resource
        for hex in map.shape.hexes_at(vertex)
        if (resource := hex_resources.get(map.hex_types[hex])) is not None
    )


def distribute(state: GameState, gains: Mapping[Color, Counter[Resource]]) -> None:
    """Hand out gains from the supply.

    When the supply can't cover everyone owed a resource, nobody gets it,
    unless only one player is owed it, who then takes what is left.
    """
    for resource in Resource:
        owed = {c: g[resource] for c, g in gains.items() if g[resource]}
        if sum(owed.values()) > state.supply[resource]:
            if len(owed) > 1:
                continue
            owed = {c: state.supply[resource] for c in owed}
        for color, n in owed.items():
            state.supply[resource] -= n
            state.player(color).hand[resource] += n
