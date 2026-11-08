from __future__ import annotations

from collections import Counter
from collections.abc import Mapping
from dataclasses import dataclass, field, replace

from catan.enums import Color, DevelopmentCard, Resource


@dataclass
class Player:
    """A seat at the table and the cards that player holds and has played.

    Pieces on the board are tracked by `Board`, and anything decided relative
    to other players (Longest Route, Largest Army, victory points) by
    `GameState`.

    Attributes:
        color: Color of this player's pieces.
        hand: Resource cards held.
        development_cards: Development cards held from earlier turns, playable now.
        new_development_cards: Cards built this turn, playable from the next.
        played_development_cards: Cards played face up so far. Victory Point
            cards are never played; they stay hidden until the game is won.
    """

    color: Color
    hand: Counter[Resource] = field(default_factory=Counter)
    development_cards: Counter[DevelopmentCard] = field(default_factory=Counter)
    new_development_cards: Counter[DevelopmentCard] = field(default_factory=Counter)
    played_development_cards: Counter[DevelopmentCard] = field(default_factory=Counter)

    @property
    def hand_size(self) -> int:
        """Return the number of resource cards in hand."""
        return self.hand.total()

    @property
    def development_card_count(self) -> int:
        """Return the number of development cards held, including new ones."""
        return self.development_cards.total() + self.new_development_cards.total()

    @property
    def knights_played(self) -> int:
        """Return the Knight cards played so far, for the Largest Army."""
        return self.played_development_cards[DevelopmentCard.KNIGHT]

    @property
    def hidden_victory_points(self) -> int:
        """Return the victory points from unrevealed cards, new or old."""
        card = DevelopmentCard.VICTORY_POINT
        return self.development_cards[card] + self.new_development_cards[card]

    def copy(self) -> Player:
        """Return a player holding the same cards, which can change independently."""
        return replace(
            self,
            hand=Counter(self.hand),
            development_cards=Counter(self.development_cards),
            new_development_cards=Counter(self.new_development_cards),
            played_development_cards=Counter(self.played_development_cards),
        )

    def can_afford(self, cost: Mapping[Resource, int]) -> bool:
        """Return whether hand covers cost."""
        return Counter(cost) <= self.hand
