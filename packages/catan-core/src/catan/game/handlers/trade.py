from __future__ import annotations

from collections.abc import Iterator
from typing import TYPE_CHECKING

from catan.enums import Color, Resource
from catan.game.actions import TradeWithSupply
from catan.game.handlers.errors import action_phase_error
from catan.game.handlers.handler import Handler
from catan.game.handlers.resources import pay
from catan.game.phase import Phase

if TYPE_CHECKING:
    from catan.game.state import GameState


class TradeWithSupplyHandler(Handler[TradeWithSupply]):
    """Trade resource cards with the supply at the best ratio the player has.

    A player's ports set the ratio: a 2:1 port for the resource given, or a
    3:1 port for any, beats the general trade.
    """

    def candidates(self, state: GameState) -> Iterator[TradeWithSupply]:
        if state.phase is Phase.ACTION:
            color = state.current_player.color
            for give in Resource:
                for take in Resource:
                    if give is not take:
                        yield TradeWithSupply(color, give, take)

    def error(self, state: GameState, action: TradeWithSupply) -> str | None:
        if error := action_phase_error(state):
            return error
        color, give, take = action.player, action.give, action.take
        if give is take:
            return f"can't trade {give} for {give}"
        ratio = supply_ratio(state, color, give)
        if state.player(color).hand[give] < ratio:
            return f"{color} needs {ratio} {give} to trade"
        if not state.supply[take]:
            return f"the supply has no {take}"
        return None

    def apply(self, state: GameState, action: TradeWithSupply) -> TradeWithSupply:
        color, give, take = action.player, action.give, action.take
        pay(state, color, {give: supply_ratio(state, color, give)})
        state.supply[take] -= 1
        state.player(color).hand[take] += 1
        return action


def supply_ratio(state: GameState, color: Color, resource: Resource) -> int:
    """Return how many of resource color must give the supply for one card.

    It is the best of the general ratio and the ratios of color's ports that
    take resource.
    """
    ports = state.board.ports_of(color)
    return min(
        [
            state.rules.trade.general_ratio,
            *(p.ratio for p in ports if p.resource is None or p.resource is resource),
        ]
    )
