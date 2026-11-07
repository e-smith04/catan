from __future__ import annotations

import random
from collections import Counter
from collections.abc import Sequence
from typing import TYPE_CHECKING

from catan.board import Board
from catan.enums import Color
from catan.game.actions import Action
from catan.game.phase import Phase
from catan.game.player import Player
from catan.game.state import GameState
from catan.game.view import PlayerView, player_view
from catan.map import setup_map

if TYPE_CHECKING:
    from catan.variants import Variant


class IllegalActionError(ValueError):
    """Raised when an action breaks the rules in the game's current state."""


class Game:
    """A game of CATAN from setup to a winner, driven entirely by actions.

    Ask `legal_actions` what may happen next and `apply` one; nothing else
    should change the game. What the game knows lives in `state`; how each
    kind of action works comes from the variant's handlers.

    Attributes:
        state: Everything about the game in progress.
    """

    def __init__(
        self,
        variant: Variant,
        board: Board,
        players: Sequence[Player],
        rng: random.Random | None = None,
    ) -> None:
        """Set up a game at the start of the starting placements.

        Args:
            variant: Map pieces, rules and handlers to play by.
            board: Board to play on, normally empty.
            players: Players in turn order; the first places first.
            rng: Source of randomness for dice, the deck and steals.

        Raises:
            ValueError: If the number of players doesn't suit the variant or
                colors repeat.
        """
        colors = [p.color for p in players]
        counts = variant.player_counts
        if len(colors) not in counts:
            raise ValueError(
                f"{variant.name} is for {counts.start} to {counts.stop - 1} "
                f"players, got {len(colors)}"
            )
        if len(set(colors)) != len(colors):
            raise ValueError(f"players need distinct colors, got {colors}")

        rules = variant.rules
        rng = rng or random.Random()
        deck = list(Counter(rules.development_cards.deck).elements())
        rng.shuffle(deck)
        self.state = GameState(
            variant=variant,
            board=board,
            players=tuple(players),
            rng=rng,
            supply=Counter(rules.supply),
            deck=deck,
        )

    @classmethod
    def new(
        cls,
        variant: Variant,
        colors: Sequence[Color],
        rng: random.Random | None = None,
        *,
        shuffle_frame: bool = True,
        balanced: bool = False,
    ) -> Game:
        """Start a game of variant with fresh players on a map set up at random.

        The game starts with the players placing their starting pieces.

        Args:
            variant: Map pieces, rules and handlers to play by.
            colors: Players' colors in turn order, the first player first.
            rng: Source of randomness for the map and the game.
            shuffle_frame: Whether to shuffle the sea frame pieces, moving the
                ports; see `setup_map`.
            balanced: Whether to lay the number discs in the rulebook's
                spiral rather than at random; see `setup_map`.

        Raises:
            ValueError: If the number of players doesn't suit the variant,
                colors repeat, or the map can't be set up as asked.
        """
        rng = rng or random.Random()
        map = setup_map(
            variant.map_components, rng, shuffle_frame=shuffle_frame, balanced=balanced
        )
        start = variant.robber_start
        robber = None if start is None else start(map)
        return cls(variant, Board(map, robber), [Player(c) for c in colors], rng)

    def legal_actions[A: Action = Action](
        self, player: Color | None = None, *, action_type: type[A] | None = None
    ) -> list[A]:
        """Return the actions that may be applied now, in a stable order.

        Random outcomes are left unset, so each choice appears once. Kinds of
        action with too many choices to list, such as trade offers, are left
        out; build those directly and check them with `is_legal`.

        Only send a player their own actions: others' can reveal hidden
        cards, as discards are built from the hand.

        Args:
            player: Only this player's actions; None for everyone's.
            action_type: Only actions of this type or its subclasses, such as
                `BuildRoad`; None for every type. Only the matching types'
                handlers are checked.

        Returns:
            The actions, typed as a list of action_type when it's given, or of
            `Action` when it isn't.
        """
        state = self.state
        handlers = state.variant.handlers
        if action_type is not None:
            handlers = {t: h for t, h in handlers.items() if issubclass(t, action_type)}
        current = state.current_player.color
        actions: list[A] = []
        for handler in handlers.values():
            # Only the current player takes most kinds of action.
            if player not in (None, current) and not handler.anyone_may_act:
                continue
            for action in handler.candidates(state):
                if player in (None, action.player) and self._error(action) is None:
                    actions.append(action)
        return actions

    def is_legal(self, action: Action) -> bool:
        """Return whether action may be applied now."""
        return self._error(action) is None

    def view(self, color: Color) -> PlayerView:
        """Return what color can know about the game now.

        That is everything public, plus their own cards; see `PlayerView`.

        Raises:
            KeyError: If no one is playing color.
        """
        return player_view(self.state, color)

    def apply(self, action: Action) -> Action:
        """Carry out action, then check for a winner.

        Returns:
            The action as recorded in the log, with random outcomes filled in.

        Raises:
            IllegalActionError: If the action breaks the rules right now.
        """
        if error := self._error(action):
            raise IllegalActionError(error)
        state = self.state
        action = state.variant.handlers[type(action)].apply(state, action)
        state.log.append(action)

        # Only the current player can win. Someone who reaches the target on
        # another player's turn, say by being handed the Longest Route, is
        # caught here once `EndTurn` makes them current.
        if state.phase is not Phase.SETUP:
            current = state.current_player.color
            if state.victory_points(current) >= state.rules.victory_points_to_win:
                state.winner = current
                state.phase = Phase.GAME_OVER
        return action

    def _error(self, action: Action) -> str | None:
        """Return why action can't be applied now, or None if it can."""
        state = self.state
        if state.phase is Phase.GAME_OVER:
            return "the game is over"
        handler = state.variant.handlers.get(type(action))
        if handler is None:
            return f"{state.variant.name} has no {type(action).__name__} action"
        if not state.is_playing(action.player):
            return f"{action.player} is not playing"
        current = state.current_player.color
        if not handler.anyone_may_act and action.player != current:
            return f"it is {current}'s turn"
        return handler.error(state, action)
