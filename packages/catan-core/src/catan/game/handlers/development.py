from __future__ import annotations

from abc import abstractmethod
from collections import Counter
from collections.abc import Iterator
from fractions import Fraction
from itertools import combinations_with_replacement
from typing import TYPE_CHECKING, ClassVar

from catan.enums import DevelopmentCard, Resource
from catan.game.actions import (
    Action,
    BuildDevelopmentCard,
    ChanceOutcome,
    DrawnCard,
    PlayInvention,
    PlayKnight,
    PlayMonopoly,
    PlayRoadBuilding,
)
from catan.game.bonus_tiles import largest_army_holder
from catan.game.handlers.building import end_road_building_if_stuck
from catan.game.handlers.errors import WAITING_FOR, action_phase_error, cost_error
from catan.game.handlers.handler import Handler
from catan.game.handlers.resources import pay
from catan.game.phase import Phase

if TYPE_CHECKING:
    from catan.game.state import GameState

# A development card may be played before rolling as well as after.
_PLAY_PHASES = (Phase.PRODUCTION, Phase.ACTION)


class BuildDevelopmentCardHandler(Handler[BuildDevelopmentCard]):
    """Build a development card, playable from the next turn.

    Chance decides the card: each card left in the deck is equally likely to be
    drawn.
    """

    def candidates(self, state: GameState) -> Iterator[BuildDevelopmentCard]:
        if state.phase is Phase.ACTION:
            yield BuildDevelopmentCard(state.current_player.color)

    def error(self, state: GameState, action: BuildDevelopmentCard) -> str | None:
        if error := action_phase_error(state) or cost_error(
            state, action.player, state.rules.development_cards.cost
        ):
            return error
        if not state.deck.total():
            return "the development deck is empty"
        return None

    def apply(self, state: GameState, action: BuildDevelopmentCard) -> None:
        pay(state, action.player, state.rules.development_cards.cost)
        state.awaiting_chance = action
        state.phase = Phase.CHANCE

    def outcomes(self, state: GameState) -> Iterator[tuple[DrawnCard, Fraction]]:
        left = state.deck.total()
        for card, n in sorted(state.deck.items()):
            if n:
                yield DrawnCard(card), Fraction(n, left)

    def resolve(self, state: GameState, outcome: ChanceOutcome) -> None:
        assert isinstance(outcome, DrawnCard) and outcome.card is not None
        assert isinstance(state.awaiting_chance, BuildDevelopmentCard)
        state.deck[outcome.card] -= 1
        buyer = state.player(state.awaiting_chance.player)
        buyer.new_development_cards[outcome.card] += 1
        state.phase = Phase.ACTION


class PlayCardHandler[A: Action](Handler[A]):
    """Play a development card: one per turn, built on an earlier turn.

    Subclasses set the card and carry out its effect in `play`.

    Attributes:
        card: Card played.
    """

    card: ClassVar[DevelopmentCard]

    def error(self, state: GameState, action: A) -> str | None:
        if state.phase not in _PLAY_PHASES:
            return WAITING_FOR[state.phase]
        if state.development_card_played:
            return "only one development card may be played per turn"
        if not state.player(action.player).development_cards[self.card]:
            return f"no playable {self.card} in hand"
        return None

    def apply(self, state: GameState, action: A) -> None:
        player = state.player(action.player)
        player.development_cards[self.card] -= 1
        player.played_development_cards[self.card] += 1
        state.development_card_played = True
        self.play(state, action)

    @abstractmethod
    def play(self, state: GameState, action: A) -> None:
        """Carry out the card's effect."""


class PlayKnightHandler(PlayCardHandler[PlayKnight]):
    """Play a Knight card, then activate the robber."""

    card = DevelopmentCard.KNIGHT

    def candidates(self, state: GameState) -> Iterator[PlayKnight]:
        if state.phase in _PLAY_PHASES:
            yield PlayKnight(state.current_player.color)

    def play(self, state: GameState, action: PlayKnight) -> None:
        state.largest_army_holder = largest_army_holder(
            {p.color: p.knights_played for p in state.players},
            state.largest_army_holder,
            state.rules.largest_army.minimum,
        )
        state.resume_phase, state.phase = state.phase, Phase.ACTIVATE_ROBBER


class PlayRoadBuildingHandler(PlayCardHandler[PlayRoadBuilding]):
    """Play Road Building, then build free roads."""

    card = DevelopmentCard.ROAD_BUILDING

    def candidates(self, state: GameState) -> Iterator[PlayRoadBuilding]:
        if state.phase in _PLAY_PHASES:
            yield PlayRoadBuilding(state.current_player.color)

    def play(self, state: GameState, action: PlayRoadBuilding) -> None:
        state.free_roads = state.rules.development_cards.road_building_roads
        state.resume_phase, state.phase = state.phase, Phase.ROAD_BUILDING
        end_road_building_if_stuck(state)


class PlayInventionHandler(PlayCardHandler[PlayInvention]):
    """Play Invention, taking resources from the supply."""

    card = DevelopmentCard.INVENTION

    def candidates(self, state: GameState) -> Iterator[PlayInvention]:
        if state.phase in _PLAY_PHASES:
            color = state.current_player.color
            n = state.rules.development_cards.invention_resources
            for cards in combinations_with_replacement(sorted(Resource), n):
                yield PlayInvention(color, cards)

    def error(self, state: GameState, action: PlayInvention) -> str | None:
        if error := super().error(state, action):
            return error
        n = state.rules.development_cards.invention_resources
        if len(action.cards) != n:
            return f"Invention takes exactly {n} resource cards"
        if not Counter(action.cards) <= state.supply:
            return "the supply doesn't have those resources"
        return None

    def play(self, state: GameState, action: PlayInvention) -> None:
        state.supply.subtract(action.cards)
        state.player(action.player).hand.update(action.cards)


class PlayMonopolyHandler(PlayCardHandler[PlayMonopoly]):
    """Play Monopoly, taking every card of one resource from the others."""

    card = DevelopmentCard.MONOPOLY

    def candidates(self, state: GameState) -> Iterator[PlayMonopoly]:
        if state.phase in _PLAY_PHASES:
            color = state.current_player.color
            for resource in Resource:
                yield PlayMonopoly(color, resource)

    def play(self, state: GameState, action: PlayMonopoly) -> None:
        player = state.player(action.player)
        for other in state.players:
            if other is not player:
                player.hand[action.resource] += other.hand.pop(action.resource, 0)
