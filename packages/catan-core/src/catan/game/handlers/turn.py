from __future__ import annotations

from collections.abc import Iterator
from typing import TYPE_CHECKING

from catan.game.actions import EndTurn, Roll
from catan.game.handlers.errors import WAITING_FOR, action_phase_error
from catan.game.handlers.handler import Handler
from catan.game.handlers.resources import distribute, production
from catan.game.phase import Phase

if TYPE_CHECKING:
    from catan.game.state import GameState


class RollHandler(Handler[Roll]):
    """Roll for production, or on the robber roll, discard and activate the robber."""

    def candidates(self, state: GameState) -> Iterator[Roll]:
        if state.phase is Phase.PRODUCTION:
            yield Roll(state.current_player.color)

    def error(self, state: GameState, action: Roll) -> str | None:
        if state.phase is not Phase.PRODUCTION:
            return WAITING_FOR[state.phase]
        dice = action.dice
        if dice is not None and (len(dice) != 2 or not all(1 <= d <= 6 for d in dice)):
            return f"{dice} is not a roll of two dice"
        return None

    def apply(self, state: GameState, action: Roll) -> Roll:
        rng = state.rng
        dice = action.dice or (rng.randint(1, 6), rng.randint(1, 6))
        total = sum(dice)
        if total == state.rules.robber_roll:
            state.must_discard = {
                p.color: p.hand_size // 2
                for p in state.players
                if p.hand_size > state.rules.hand_limit
            }
            state.resume_phase = Phase.ACTION
            state.phase = Phase.DISCARD if state.must_discard else Phase.ACTIVATE_ROBBER
        else:
            distribute(state, production(state, total))
            state.phase = Phase.ACTION
        return Roll(action.player, dice)


class EndTurnHandler(Handler[EndTurn]):
    """End the turn; cards built this turn become playable."""

    def candidates(self, state: GameState) -> Iterator[EndTurn]:
        if state.phase is Phase.ACTION:
            yield EndTurn(state.current_player.color)

    def error(self, state: GameState, action: EndTurn) -> str | None:
        return action_phase_error(state)

    def apply(self, state: GameState, action: EndTurn) -> EndTurn:
        player = state.current_player
        player.development_cards.update(player.new_development_cards)
        player.new_development_cards.clear()
        state.development_card_played = False
        state.current_index = (state.current_index + 1) % len(state.players)
        state.phase = Phase.PRODUCTION
        return action
