from __future__ import annotations

from collections.abc import Iterable, Mapping
from dataclasses import dataclass
from types import MappingProxyType
from typing import TYPE_CHECKING

from catan.board import Board
from catan.enums import Color, DevelopmentCard, Resource
from catan.game.actions import (
    Action,
    ActivateRobber,
    BuildDevelopmentCard,
    ChanceOutcome,
    DrawnCard,
    OfferTrade,
    StolenCard,
)
from catan.game.phase import Phase
from catan.grid import Vertex

if TYPE_CHECKING:
    from catan.game.state import GameState
    from catan.variants import Variant


@dataclass(frozen=True)
class PublicPlayer:
    """What every player can see of one player.

    Attributes:
        color: Color of the player's pieces.
        hand_size: Resource cards they hold.
        development_card_count: Development cards they hold, including any
            built this turn.
        played_development_cards: Cards they have played face up.
        victory_points: Victory points everyone can count, leaving out
            unrevealed Victory Point cards.
    """

    color: Color
    hand_size: int
    development_card_count: int
    played_development_cards: Mapping[DevelopmentCard, int]
    victory_points: int


@dataclass(frozen=True)
class PlayerView:
    """What one player can know about a game: everything public, plus their cards.

    A snapshot: it doesn't change as the game goes on, and changing its board
    doesn't change the game.

    Attributes:
        color: Player the view is for.
        variant: Map pieces, rules and handlers being played.
        board: Copy of the map and pieces.
        players: What everyone can see of each player, in turn order.
        hand: Resource cards the viewer holds.
        development_cards: Development cards the viewer holds from earlier
            turns.
        new_development_cards: Development cards the viewer built this turn.
        supply: Resource cards not held by anyone.
        deck_size: Development cards left in the deck.
        phase: What the game is waiting for.
        current_player: Player whose turn it is, or who places next in setup.
        awaiting_chance: The action waiting for chance to finish it, if any.
        waiting_for: Players the game is waiting on, in turn order; see
            `GameState.waiting_for`.
        setup_vertex: The starting settlement still waiting for its road.
        must_discard: Cards each player still owes after the robber roll.
        free_roads: Free roads left to build from a Road Building card.
        development_card_played: Whether a development card has been played
            this turn.
        trade_offer: The current player's open trade offer, if any.
        trade_responses: Whether each player who has answered the open trade
            offer accepted it.
        longest_route_holder: Who holds the Longest Route.
        largest_army_holder: Who holds the Largest Army.
        winner: The winner, once the game is over.
        log: Actions and chance outcomes applied so far, with cards the viewer
            didn't see drawn or stolen left as None.
    """

    color: Color
    variant: Variant
    board: Board
    players: tuple[PublicPlayer, ...]
    hand: Mapping[Resource, int]
    development_cards: Mapping[DevelopmentCard, int]
    new_development_cards: Mapping[DevelopmentCard, int]
    supply: Mapping[Resource, int]
    deck_size: int
    phase: Phase
    current_player: Color
    awaiting_chance: Action | None
    waiting_for: tuple[Color, ...]
    setup_vertex: Vertex | None
    must_discard: Mapping[Color, int]
    free_roads: int
    development_card_played: bool
    trade_offer: OfferTrade | None
    trade_responses: Mapping[Color, bool]
    longest_route_holder: Color | None
    largest_army_holder: Color | None
    winner: Color | None
    log: tuple[Action | ChanceOutcome, ...]

    @property
    def victory_points(self) -> int:
        """Return the viewer's victory points, counting their hidden cards."""
        public = next(p for p in self.players if p.color == self.color)
        card = DevelopmentCard.VICTORY_POINT
        hidden = self.development_cards.get(card, 0)
        return public.victory_points + hidden + self.new_development_cards.get(card, 0)


def player_view(state: GameState, color: Color) -> PlayerView:
    """Return what color can know about the game in state.

    Raises:
        KeyError: If no one is playing color.
    """
    me = state.player(color)
    return PlayerView(
        color=color,
        variant=state.variant,
        board=state.board.copy(),
        players=tuple(
            PublicPlayer(
                color=p.color,
                hand_size=p.hand_size,
                development_card_count=p.development_card_count,
                played_development_cards=_frozen(p.played_development_cards),
                victory_points=state.victory_points(p.color, hidden=False),
            )
            for p in state.players
        ),
        hand=_frozen(me.hand),
        development_cards=_frozen(me.development_cards),
        new_development_cards=_frozen(me.new_development_cards),
        supply=_frozen(state.supply),
        deck_size=state.deck.total(),
        phase=state.phase,
        current_player=state.current_player.color,
        awaiting_chance=state.awaiting_chance,
        waiting_for=state.waiting_for(),
        setup_vertex=state.setup_vertex,
        must_discard=MappingProxyType(dict(state.must_discard)),
        free_roads=state.free_roads,
        development_card_played=state.development_card_played,
        trade_offer=state.trade_offer,
        trade_responses=MappingProxyType(dict(state.trade_responses)),
        longest_route_holder=state.longest_route_holder,
        largest_army_holder=state.largest_army_holder,
        winner=state.winner,
        log=_redact(state.log, color),
    )


def _frozen[K](counts: Mapping[K, int]) -> Mapping[K, int]:
    """Return a read-only copy of counts, leaving out anything at zero."""
    return MappingProxyType({k: n for k, n in counts.items() if n})


def _redact(
    log: Iterable[Action | ChanceOutcome], color: Color
) -> tuple[Action | ChanceOutcome, ...]:
    """Return log as color saw it, hiding cards drawn or stolen out of sight.

    A drawn development card is seen only by the player who built it, and a
    stolen card only by the thief and the victim. Each outcome follows the
    action it finishes, which says who those players are.
    """
    seen: list[Action | ChanceOutcome] = []
    previous: Action | ChanceOutcome | None = None
    for move in log:
        match move, previous:
            case DrawnCard(), BuildDevelopmentCard(player=buyer) if color != buyer:
                move = DrawnCard(None)
            case StolenCard(), ActivateRobber(player=thief, victim=victim) if (
                color
                not in (
                    thief,
                    victim,
                )
            ):
                move = StolenCard(None)
        seen.append(move)
        previous = move
    return tuple(seen)
