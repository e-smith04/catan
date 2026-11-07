from __future__ import annotations

from collections.abc import Iterator
from typing import TYPE_CHECKING

from catan.enums import BuildingType, Color
from catan.game.actions import BuildCity, BuildRoad, BuildSettlement
from catan.game.bonus_tiles import longest_route_holder
from catan.game.handlers.errors import (
    action_phase_error,
    cost_error,
    pieces_error,
    spot_error,
)
from catan.game.handlers.handler import Handler
from catan.game.handlers.resources import distribute, pay, starting_resources
from catan.game.phase import Phase

if TYPE_CHECKING:
    from catan.game.state import GameState


class BuildSettlementHandler(Handler[BuildSettlement]):
    """Build a settlement, free when placing the starting pieces.

    The second starting settlement collects its starting resources.
    """

    def candidates(self, state: GameState) -> Iterator[BuildSettlement]:
        color = state.current_player.color
        if state.phase is Phase.SETUP:
            spots = state.board.settlement_spots(color, setup=True)
        elif state.phase is Phase.ACTION:
            spots = state.board.settlement_spots(color)
        else:
            return
        for vertex in sorted(spots):
            yield BuildSettlement(color, vertex)

    def error(self, state: GameState, action: BuildSettlement) -> str | None:
        color, vertex = action.player, action.vertex
        if state.phase is Phase.SETUP:
            if state.setup_vertex is not None:
                return "place a road next to your new settlement first"
            return spot_error(vertex in state.board.settlement_spots(color, setup=True))
        return (
            action_phase_error(state)
            or pieces_error(state, color, BuildingType.SETTLEMENT)
            or cost_error(state, color, state.rules.settlement.cost)
            or spot_error(vertex in state.board.settlement_spots(color))
        )

    def apply(self, state: GameState, action: BuildSettlement) -> BuildSettlement:
        color, vertex = action.player, action.vertex
        if state.phase is Phase.SETUP:
            state.board.place_settlement(vertex, color, setup=True)
            state.setup_vertex = vertex
            if state.current_index >= len(state.players):
                distribute(state, {color: starting_resources(state, vertex)})
            return action
        pay(state, color, state.rules.settlement.cost)
        state.board.place_settlement(vertex, color)
        # A new settlement can cut through an opponent's road.
        _update_longest_route(state)
        return action


class BuildCityHandler(Handler[BuildCity]):
    """Upgrade a settlement to a city."""

    def candidates(self, state: GameState) -> Iterator[BuildCity]:
        if state.phase is Phase.ACTION:
            color = state.current_player.color
            for vertex in sorted(state.board.city_spots(color)):
                yield BuildCity(color, vertex)

    def error(self, state: GameState, action: BuildCity) -> str | None:
        color = action.player
        return (
            action_phase_error(state)
            or pieces_error(state, color, BuildingType.CITY)
            or cost_error(state, color, state.rules.city.cost)
            or spot_error(action.vertex in state.board.city_spots(color))
        )

    def apply(self, state: GameState, action: BuildCity) -> BuildCity:
        pay(state, action.player, state.rules.city.cost)
        state.board.place_city(action.vertex, action.player)
        return action


class BuildRoadHandler(Handler[BuildRoad]):
    """Build a road, free when placing the starting pieces or from Road Building.

    The starting road must touch the settlement just placed, and finishes
    that player's placement.
    """

    def candidates(self, state: GameState) -> Iterator[BuildRoad]:
        if state.phase in (Phase.SETUP, Phase.ROAD_BUILDING, Phase.ACTION):
            color = state.current_player.color
            for edge in sorted(state.board.road_spots(color)):
                yield BuildRoad(color, edge)

    def error(self, state: GameState, action: BuildRoad) -> str | None:
        color, edge = action.player, action.edge
        legal = edge in state.board.road_spots(color)
        if state.phase is Phase.SETUP:
            if state.setup_vertex is None:
                return "place a settlement first"
            return spot_error(legal and state.setup_vertex in edge.vertices())
        if _roads_left(state, color) == 0:
            return "no roads left"
        if state.phase is Phase.ROAD_BUILDING:
            return spot_error(legal)
        return (
            action_phase_error(state)
            or cost_error(state, color, state.rules.road.cost)
            or spot_error(legal)
        )

    def apply(self, state: GameState, action: BuildRoad) -> BuildRoad:
        color = action.player
        if state.phase is Phase.ACTION:
            pay(state, color, state.rules.road.cost)
        state.board.place_road(action.edge, color)
        _update_longest_route(state)

        if state.phase is Phase.SETUP:
            state.setup_vertex = None
            state.current_index += 1
            if state.current_index == len(state.setup_order):
                state.current_index = 0
                state.phase = Phase.PRODUCTION
        elif state.phase is Phase.ROAD_BUILDING:
            state.free_roads -= 1
            end_road_building_if_stuck(state)
        return action


def end_road_building_if_stuck(state: GameState) -> None:
    """Return to the interrupted phase once no free road can be built."""
    color = state.current_player.color
    if (
        not state.free_roads
        or not _roads_left(state, color)
        or not state.board.road_spots(color)
    ):
        state.free_roads = 0
        state.phase = state.resume_phase


def _roads_left(state: GameState, color: Color) -> int:
    """Return how many roads color has left to build."""
    return state.rules.road.per_player - sum(
        c == color for c in state.board.roads.values()
    )


def _update_longest_route(state: GameState) -> None:
    """Update who holds the Longest Route after a road is built or a route is broken."""
    lengths = {p.color: state.board.route_length(p.color) for p in state.players}
    state.longest_route_holder = longest_route_holder(
        lengths, state.longest_route_holder, state.rules.longest_route.minimum
    )
