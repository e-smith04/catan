from __future__ import annotations

from collections import Counter
from collections.abc import Iterator
from typing import TYPE_CHECKING

from catan.enums import Color, Resource
from catan.game.actions import (
    AcceptTrade,
    ConfirmTrade,
    DeclineTrade,
    OfferTrade,
    TradeWithSupply,
    WithdrawTrade,
)
from catan.game.handlers.errors import WAITING_FOR, action_phase_error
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


class OfferTradeHandler(Handler[OfferTrade]):
    """Offer the other players a trade, opening the Trade phase.

    Offers are never listed as candidates: any cards for any others is too
    many to list. Build them directly and pass them to `Game.apply`.
    """

    def candidates(self, state: GameState) -> Iterator[OfferTrade]:
        yield from ()

    def error(self, state: GameState, action: OfferTrade) -> str | None:
        if error := action_phase_error(state):
            return error
        give, take = action.give, action.take
        if not give or not take:
            return "a trade must give and take cards"
        if matching := sorted(set(give) & set(take)):
            return f"can't trade {matching[0]} for {matching[0]}"
        if not state.player(action.player).can_afford(Counter(give)):
            return f"{action.player} doesn't hold those cards"
        return None

    def apply(self, state: GameState, action: OfferTrade) -> OfferTrade:
        state.trade_offer = action
        state.trade_responses = {}
        state.phase = Phase.TRADE
        return action


class AcceptTradeHandler(Handler[AcceptTrade]):
    """Accept the open trade offer; any player but the one who made it."""

    anyone_may_act = True

    def candidates(self, state: GameState) -> Iterator[AcceptTrade]:
        for color in _waiting_to_answer(state):
            yield AcceptTrade(color)

    def error(self, state: GameState, action: AcceptTrade) -> str | None:
        if error := _answer_error(state, action.player):
            return error
        offer = _open_offer(state)
        if not state.player(action.player).can_afford(Counter(offer.take)):
            return f"{action.player} doesn't hold the cards asked for"
        return None

    def apply(self, state: GameState, action: AcceptTrade) -> AcceptTrade:
        state.trade_responses[action.player] = True
        return action


class DeclineTradeHandler(Handler[DeclineTrade]):
    """Decline the open trade offer; any player but the one who made it."""

    anyone_may_act = True

    def candidates(self, state: GameState) -> Iterator[DeclineTrade]:
        for color in _waiting_to_answer(state):
            yield DeclineTrade(color)

    def error(self, state: GameState, action: DeclineTrade) -> str | None:
        return _answer_error(state, action.player)

    def apply(self, state: GameState, action: DeclineTrade) -> DeclineTrade:
        state.trade_responses[action.player] = False
        return action


class ConfirmTradeHandler(Handler[ConfirmTrade]):
    """Trade with a player who accepted, closing the offer.

    The player who made the offer may confirm as soon as anyone accepts,
    without waiting for the rest to answer.
    """

    def candidates(self, state: GameState) -> Iterator[ConfirmTrade]:
        if state.phase is Phase.TRADE:
            offer = _open_offer(state)
            for color, accepted in state.trade_responses.items():
                if accepted:
                    yield ConfirmTrade(offer.player, color)

    def error(self, state: GameState, action: ConfirmTrade) -> str | None:
        if error := _no_offer_error(state):
            return error
        if not state.trade_responses.get(action.partner):
            return f"{action.partner} hasn't accepted the offer"
        return None

    def apply(self, state: GameState, action: ConfirmTrade) -> ConfirmTrade:
        offer = _open_offer(state)
        give, take = Counter(offer.give), Counter(offer.take)
        proposer, partner = state.player(offer.player), state.player(action.partner)
        proposer.hand.subtract(give)
        partner.hand.update(give)
        partner.hand.subtract(take)
        proposer.hand.update(take)
        _close_offer(state)
        return action


class WithdrawTradeHandler(Handler[WithdrawTrade]):
    """Withdraw the open trade offer without trading."""

    def candidates(self, state: GameState) -> Iterator[WithdrawTrade]:
        if state.phase is Phase.TRADE:
            yield WithdrawTrade(_open_offer(state).player)

    def error(self, state: GameState, action: WithdrawTrade) -> str | None:
        return _no_offer_error(state)

    def apply(self, state: GameState, action: WithdrawTrade) -> WithdrawTrade:
        _close_offer(state)
        return action


def _open_offer(state: GameState) -> OfferTrade:
    """Return the open trade offer; only call this in the Trade phase."""
    assert state.trade_offer is not None
    return state.trade_offer


def _waiting_to_answer(state: GameState) -> list[Color]:
    """Return the players yet to answer the open trade offer, if any."""
    if state.phase is not Phase.TRADE:
        return []
    offer = _open_offer(state)
    return [
        p.color
        for p in state.players
        if p.color != offer.player and p.color not in state.trade_responses
    ]


def _answer_error(state: GameState, color: Color) -> str | None:
    """Return why color can't answer the open trade offer, or None if they can."""
    if error := _no_offer_error(state):
        return error
    if color == _open_offer(state).player:
        return f"{color} made this offer"
    if color in state.trade_responses:
        return f"{color} has already answered"
    return None


def _no_offer_error(state: GameState) -> str | None:
    """Return why there's no trade offer to act on, or None if one is open."""
    if state.phase is Phase.TRADE:
        return None
    if state.phase is Phase.ACTION:
        return "no trade offer is open"
    return WAITING_FOR[state.phase]


def _close_offer(state: GameState) -> None:
    """Clear the open trade offer and return to the Action phase."""
    state.trade_offer = None
    state.trade_responses = {}
    state.phase = Phase.ACTION
