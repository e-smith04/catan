from __future__ import annotations

from collections import Counter
from collections.abc import Iterator
from fractions import Fraction
from itertools import combinations_with_replacement
from typing import TYPE_CHECKING

from catan.enums import Color
from catan.game.actions import ActivateRobber, ChanceOutcome, Discard, StolenCard
from catan.game.handlers.errors import WAITING_FOR
from catan.game.handlers.handler import Handler
from catan.game.phase import Phase

if TYPE_CHECKING:
    from catan.game.state import GameState
    from catan.grid import Hex


class DiscardHandler(Handler[Discard]):
    """Discard half a hand larger than the hand limit after the robber roll.

    Every player who owes cards discards, whoever's turn it is; the robber is
    activated once all have.
    """

    anyone_may_act = True

    def candidates(self, state: GameState) -> Iterator[Discard]:
        for color, owed in state.must_discard.items():
            hand = state.player(color).hand
            for cards in combinations_with_replacement(sorted(hand), owed):
                yield Discard(color, cards)

    def error(self, state: GameState, action: Discard) -> str | None:
        color = action.player
        owed = state.must_discard.get(color)
        if owed is None:
            return f"{color} doesn't need to discard"
        if len(action.cards) != owed:
            return f"{color} must discard exactly {owed} cards"
        if not state.player(color).can_afford(Counter(action.cards)):
            return f"{color} doesn't hold those cards"
        return None

    def apply(self, state: GameState, action: Discard) -> None:
        cards = Counter(action.cards)
        state.player(action.player).hand.subtract(cards)
        state.supply.update(cards)
        del state.must_discard[action.player]
        if not state.must_discard:
            state.phase = Phase.ACTIVATE_ROBBER


class ActivateRobberHandler(Handler[ActivateRobber]):
    """Activate the robber: move it, then steal a card from a player beside it.

    Chance decides the card: each card in the victim's hand is equally likely
    to be taken.
    """

    def candidates(self, state: GameState) -> Iterator[ActivateRobber]:
        if state.phase is not Phase.ACTIVATE_ROBBER:
            return
        color = state.current_player.color
        for hex in sorted(state.board.robber_spots()):
            yield ActivateRobber(color, hex)
            for victim in sorted(state.board.colors_at(hex)):
                yield ActivateRobber(color, hex, victim)

    def error(self, state: GameState, action: ActivateRobber) -> str | None:
        if state.phase is not Phase.ACTIVATE_ROBBER:
            return WAITING_FOR[state.phase]
        hex, victim = action.hex, action.victim
        if hex not in state.board.robber_spots():
            return f"the robber can't move to {hex}"
        targets = _victims(state, hex, action.player)
        if victim is None and targets:
            return f"choose someone to rob from {sorted(targets)}"
        if victim is not None and victim not in targets:
            return f"{victim} can't be robbed there"
        return None

    def apply(self, state: GameState, action: ActivateRobber) -> None:
        state.board.move_robber(action.hex)
        if action.victim is None:
            state.phase = state.resume_phase
        else:
            state.awaiting_chance = action
            state.phase = Phase.CHANCE

    def outcomes(self, state: GameState) -> Iterator[tuple[StolenCard, Fraction]]:
        assert isinstance(state.awaiting_chance, ActivateRobber)
        assert state.awaiting_chance.victim is not None
        hand = state.player(state.awaiting_chance.victim).hand
        held = hand.total()
        for card, n in sorted(hand.items()):
            if n:
                yield StolenCard(card), Fraction(n, held)

    def resolve(self, state: GameState, outcome: ChanceOutcome) -> None:
        assert isinstance(outcome, StolenCard) and outcome.card is not None
        robbery = state.awaiting_chance
        assert isinstance(robbery, ActivateRobber) and robbery.victim is not None
        state.player(robbery.victim).hand[outcome.card] -= 1
        state.player(robbery.player).hand[outcome.card] += 1
        state.phase = state.resume_phase


def _victims(state: GameState, hex: Hex, thief: Color) -> set[Color]:
    """Return the players beside hex that thief can steal a card from."""
    return {
        c for c in state.board.colors_at(hex) - {thief} if state.player(c).hand_size
    }
