from __future__ import annotations

import random
from collections import Counter
from dataclasses import dataclass, field, replace
from typing import TYPE_CHECKING

from catan.board import Board
from catan.enums import BuildingType, Color, DevelopmentCard, Resource
from catan.game.actions import Action, ChanceOutcome, OfferTrade
from catan.game.phase import Phase
from catan.game.player import Player
from catan.grid import Vertex
from catan.rules import Rules

if TYPE_CHECKING:
    from catan.variants import Variant


@dataclass
class GameState:
    """Everything about a game in progress.

    Only the variant's handlers change it, as `Game.apply` carries out each
    action; change it any other way and the rules no longer hold.

    Attributes:
        variant: Map pieces, rules and handlers being played.
        board: Map and pieces.
        players: Players in turn order.
        chance_seed: Seed all chance draws from: the chance after each type of
            action gets its own stream from it, so one never shifts another.
        chance_rngs: The stream for each type of action whose chance has been
            drawn so far, by the type's name.
        supply: Resource cards not held by anyone.
        deck: Development cards left of each type, in no order: chance picks
            one as each is drawn.
        phase: What the game is waiting for.
        current_index: Index of the current player: into players, or into
            `setup_order` during setup.
        setup_vertex: The starting settlement still waiting for its road.
        resume_phase: Phase to return to after moving the robber or building
            free roads.
        awaiting_chance: The action waiting for chance to finish it, such as a
            roll waiting for the dice.
        must_discard: Cards each player still owes after the robber roll.
        trade_offer: The current player's open trade offer, if any.
        trade_responses: Whether each player who has answered the open trade
            offer accepted it.
        free_roads: Free roads left to build from a Road Building card.
        development_card_played: Whether a development card has been played
            this turn.
        longest_route_holder: Who holds the Longest Route.
        largest_army_holder: Who holds the Largest Army.
        winner: The winner, once the game is over.
        log: Actions and chance outcomes applied so far, in order.
    """

    variant: Variant
    board: Board
    players: tuple[Player, ...]
    chance_seed: int
    supply: Counter[Resource]
    deck: Counter[DevelopmentCard]
    phase: Phase = Phase.SETUP
    current_index: int = 0
    setup_vertex: Vertex | None = None
    resume_phase: Phase = Phase.ACTION
    awaiting_chance: Action | None = None
    must_discard: dict[Color, int] = field(default_factory=dict)
    trade_offer: OfferTrade | None = None
    trade_responses: dict[Color, bool] = field(default_factory=dict)
    free_roads: int = 0
    development_card_played: bool = False
    longest_route_holder: Color | None = None
    largest_army_holder: Color | None = None
    winner: Color | None = None
    log: list[Action | ChanceOutcome] = field(default_factory=list)
    chance_rngs: dict[str, random.Random] = field(default_factory=dict)

    @property
    def rules(self) -> Rules:
        """Return the rules being played by."""
        return self.variant.rules

    @property
    def setup_order(self) -> tuple[Color, ...]:
        """Return the colors in the order they place their starting pieces.

        The first round goes in turn order and the second in reverse.
        """
        colors = tuple(p.color for p in self.players)
        return colors + colors[::-1]

    @property
    def current_player(self) -> Player:
        """Return the player whose turn it is."""
        if self.phase is Phase.SETUP:
            return self.player(self.setup_order[self.current_index])
        return self.players[self.current_index]

    def copy(self) -> GameState:
        """Return a state that can change independently of this one.

        Everything that changes is copied, including where each chance stream
        has got to; the variant and the map never change, so they're shared.
        """
        rngs = {}
        for name, rng in self.chance_rngs.items():
            rngs[name] = random.Random()
            rngs[name].setstate(rng.getstate())
        return replace(
            self,
            board=self.board.copy(),
            players=tuple(p.copy() for p in self.players),
            supply=Counter(self.supply),
            deck=Counter(self.deck),
            must_discard=dict(self.must_discard),
            trade_responses=dict(self.trade_responses),
            log=list(self.log),
            chance_rngs=rngs,
        )

    def chance_rng(self, action_type: type[Action]) -> random.Random:
        """Return the random stream for the chance that finishes action_type.

        Each stream is made from `chance_seed` and action_type's name alone,
        such as `Roll` for the dice, so it gives the same results in the same
        order however the other streams are used.
        """
        name = action_type.__name__
        if name not in self.chance_rngs:
            self.chance_rngs[name] = random.Random(f"{self.chance_seed}/{name}")
        return self.chance_rngs[name]

    def waiting_for(self) -> tuple[Color, ...]:
        """Return the players the game is waiting on, in turn order.

        Usually that is just the current player. After the robber roll it is
        everyone who still owes a discard. During a trade offer it is the
        players yet to answer, and the one who made the offer, who may confirm
        or withdraw it at any time. While chance decides something, and once
        the game is over, it is nobody.
        """
        match self.phase:
            case Phase.GAME_OVER | Phase.CHANCE:
                waiting: set[Color] = set()
            case Phase.DISCARD:
                waiting = set(self.must_discard)
            case Phase.TRADE:
                # The offer's maker never answers it, so stays in this set.
                waiting = {p.color for p in self.players} - set(self.trade_responses)
            case _:
                waiting = {self.current_player.color}
        return tuple(p.color for p in self.players if p.color in waiting)

    def is_playing(self, color: Color) -> bool:
        """Return whether anyone is playing color."""
        return any(p.color == color for p in self.players)

    def player(self, color: Color) -> Player:
        """Return the player playing color.

        Raises:
            KeyError: If no one is playing color.
        """
        for player in self.players:
            if player.color == color:
                return player
        raise KeyError(color)

    def victory_points(self, color: Color, *, hidden: bool = True) -> int:
        """Return color's victory points.

        Args:
            color: Player to score.
            hidden: Whether to count unrevealed victory point cards.
        """
        rules = self.rules
        points = sum(
            rules.building(building_type).victory_points
            * self.board.count(color, building_type)
            for building_type in BuildingType
        )
        points += rules.longest_route.victory_points * (
            self.longest_route_holder == color
        )
        points += rules.largest_army.victory_points * (
            self.largest_army_holder == color
        )
        return points + (self.player(color).hidden_victory_points if hidden else 0)
