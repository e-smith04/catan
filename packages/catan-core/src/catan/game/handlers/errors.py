from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING

from catan.enums import BuildingType, Color, Resource
from catan.game.phase import Phase

if TYPE_CHECKING:
    from catan.game.state import GameState

WAITING_FOR = {
    Phase.SETUP: "place a starting settlement and road first",
    Phase.PRODUCTION: "roll the dice first",
    Phase.CHANCE: "waiting for chance to decide",
    Phase.DISCARD: "waiting for players to discard",
    Phase.ACTIVATE_ROBBER: "move the robber first",
    Phase.ACTION: "the dice have already been rolled",
    Phase.TRADE: "answer or withdraw the trade offer first",
    Phase.ROAD_BUILDING: "build the free roads first",
    Phase.GAME_OVER: "the game is over",
}


def action_phase_error(state: GameState) -> str | None:
    """Return why it isn't the Action phase, or None if it is."""
    return None if state.phase is Phase.ACTION else WAITING_FOR[state.phase]


def cost_error(
    state: GameState, color: Color, cost: Mapping[Resource, int]
) -> str | None:
    """Return why color can't pay cost, or None if they can."""
    if state.player(color).can_afford(cost):
        return None
    return f"{color} can't afford that"


def pieces_error(
    state: GameState, color: Color, building_type: BuildingType
) -> str | None:
    """Return why color has no building of building_type left, or None if they do."""
    rules = state.rules.building(building_type)
    left = rules.per_player - state.board.count(color, building_type)
    return None if left > 0 else f"no {building_type}s left"


def spot_error(legal: bool) -> str | None:
    """Return why a piece can't go where it was put, or None if it can."""
    return None if legal else "can't build there"
