from __future__ import annotations

import copy
import random
from collections import Counter
from collections.abc import Iterable, Sequence
from fractions import Fraction
from typing import TYPE_CHECKING

from catan.board import Board
from catan.enums import Color
from catan.game.actions import Action, ChanceOutcome
from catan.game.phase import Phase
from catan.game.player import Player
from catan.game.state import GameState
from catan.game.view import PlayerView, player_view
from catan.map import Map, setup_map

if TYPE_CHECKING:
    from catan.variants import Variant


class IllegalActionError(ValueError):
    """Raised when an action breaks the rules in the game's current state."""


class Game:
    """A game of CATAN from setup to a winner, driven entirely by actions.

    Ask `legal_actions` what may happen next and `apply` one; nothing else
    should change the game. What the game knows lives in `state`; how each
    kind of action works comes from the variant's handlers.

    Some actions need chance to finish them: a roll needs the dice, building
    a development card needs a draw, and robbing needs a stolen card. With
    `auto_chance` the game samples these itself as soon as they're due.
    Without it, the game waits in the Chance phase until a `ChanceOutcome`
    from `chance_outcomes` is applied, such as a roll made with real dice or
    a branch an AI is exploring.

    Each kind of chance draws from its own stream, all made from one seed:
    the dice come in the same order however many cards are drawn, and cards
    are drawn in the same order whenever they're bought, as if the deck were
    shuffled once. Steals have their own stream too.

    Not safe to use from several threads at once.

    Attributes:
        state: Everything about the game in progress.
        auto_chance: Whether chance outcomes are sampled and applied as soon
            as they're due.
    """

    def __init__(
        self,
        variant: Variant,
        board: Board,
        players: Sequence[Player],
        *,
        chance_seed: int | None = None,
        auto_chance: bool = True,
    ) -> None:
        """Set up a game at the start of the starting placements.

        Args:
            variant: Map pieces, rules and handlers to play by.
            board: Board to play on, normally empty.
            players: Players in turn order; the first places first.
            chance_seed: Seed for the chance outcomes the game samples; see
                `GameState.chance_seed`. If None, an unpredictable one is made.
                Keep it secret: it foretells every roll and card.
            auto_chance: Whether to sample and apply chance outcomes as soon
                as they're due; otherwise they wait to be applied.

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
        self.auto_chance = auto_chance
        self.state = GameState(
            variant=variant,
            board=board,
            players=tuple(players),
            chance_seed=(
                random.Random().getrandbits(128) if chance_seed is None else chance_seed
            ),
            supply=Counter(rules.supply),
            deck=Counter(rules.development_cards.deck),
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
        auto_chance: bool = True,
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
            auto_chance: Whether to sample and apply chance outcomes as soon
                as they're due; otherwise they wait to be applied.

        Raises:
            ValueError: If the number of players doesn't suit the variant,
                colors repeat, or the map can't be set up as asked.
        """
        rng = rng or random.Random()
        map = setup_map(
            variant.map_components, rng, shuffle_frame=shuffle_frame, balanced=balanced
        )
        return cls(
            variant,
            variant.starting_board(map),
            [Player(c) for c in colors],
            chance_seed=rng.getrandbits(128),
            auto_chance=auto_chance,
        )

    @classmethod
    def replay(
        cls,
        variant: Variant,
        map: Map,
        colors: Sequence[Color],
        log: Iterable[Action | ChanceOutcome],
        *,
        chance_seed: int | None = None,
        auto_chance: bool = True,
    ) -> Game:
        """Rebuild a game from how it started and its log.

        With chance_seed, chance is drawn from the seed's streams just as the
        game drew it, so the log may leave chance outcomes out, and any it has
        are checked against those draws. The rebuilt game then carries on
        exactly as the original would have: storing a game's map, seating,
        chance_seed and actions is enough to resume it.

        Without chance_seed, every chance outcome must be in the log, as when
        they came from real dice; the rebuilt game draws any later ones with
        a new seed.

        Args:
            variant: Map pieces, rules and handlers the game was played by.
            map: Map the game was played on.
            colors: Players' colors in turn order, the first player first.
            log: The game's full log, or just its actions with chance_seed; not
                a player's view of it, which hides cards.
            chance_seed: The original game's `GameState.chance_seed`.
            auto_chance: Whether the rebuilt game samples chance outcomes as
                soon as they're due from then on.

        Raises:
            ValueError: If the log breaks the rules, or has a chance outcome
                that isn't what chance_seed draws.
        """
        game = cls(
            variant,
            variant.starting_board(map),
            [Player(c) for c in colors],
            chance_seed=chance_seed,
            auto_chance=False,
        )
        moves = list(log)
        for i, move in enumerate(moves):
            if isinstance(move, ChanceOutcome) and chance_seed is not None:
                drawn = game.sample_chance()
                if drawn != move:
                    raise ValueError(
                        f"move {i} is {move}, but chance_seed draws {drawn}"
                    )
            try:
                game.apply(move)
            except IllegalActionError as error:
                raise ValueError(
                    f"move {i}, {move}, can't be replayed: {error}"
                ) from error
            next_move = moves[i + 1] if i + 1 < len(moves) else None
            if (
                chance_seed is not None
                and game.state.phase is Phase.CHANCE
                and not isinstance(next_move, ChanceOutcome)
            ):
                game.apply(game.sample_chance())
        game.auto_chance = auto_chance
        return game

    def legal_actions[A: Action = Action](
        self, player: Color | None = None, *, action_type: type[A] | None = None
    ) -> list[A]:
        """Return the actions that may be applied now, in a stable order.

        Kinds of action with too many choices to list, such as trade offers,
        are left out; build those directly and check them with `is_legal`.
        Chance outcomes are never listed here; see `chance_outcomes`.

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

    def chance_outcomes(self) -> list[tuple[ChanceOutcome, Fraction]]:
        """Return what chance can decide now, with each outcome's odds.

        Empty unless an action is waiting for chance; the odds then add up to
        one. Applying any of the outcomes finishes the waiting action.
        """
        state = self.state
        if state.awaiting_chance is None:
            return []
        handler = state.variant.handlers[type(state.awaiting_chance)]
        return [(outcome, odds) for outcome, odds in handler.outcomes(state) if odds]

    def sample_chance(self) -> ChanceOutcome:
        """Return an outcome picked by chance from `chance_outcomes`, unapplied.

        The pick is made at each outcome's odds, from the random stream for the
        kind of action waiting; see `GameState.chance_rng`.

        Raises:
            ValueError: If nothing is waiting for chance.
        """
        outcomes = self.chance_outcomes()
        if not outcomes:
            raise ValueError("nothing is waiting for chance")
        state = self.state
        assert state.awaiting_chance is not None
        rng = state.chance_rng(type(state.awaiting_chance))
        population, weights = zip(*outcomes, strict=True)
        return rng.choices(population, weights)[0]

    def is_legal(self, move: Action | ChanceOutcome) -> bool:
        """Return whether an action or chance outcome may be applied now."""
        return self._error(move) is None

    def view(self, color: Color) -> PlayerView:
        """Return what color can know about the game now.

        That is everything public, plus their own cards; see `PlayerView`.

        Raises:
            KeyError: If no one is playing color.
        """
        return player_view(self.state, color)

    def copy(self) -> Game:
        """Return a game in the same state, which can be played independently.

        The copy draws the same chance outcomes the original would, so playing
        it on reveals the original's future rolls and cards. To explore other
        chances, apply outcomes from `chance_outcomes` yourself.
        """
        game = copy.copy(self)
        game.state = self.state.copy()
        return game

    def apply(self, move: Action | ChanceOutcome) -> None:
        """Carry out an action or chance outcome, then check for a winner.

        With `auto_chance`, any chance outcome the move leaves due is then
        sampled and applied too.

        Raises:
            IllegalActionError: If the move breaks the rules right now.
        """
        if error := self._error(move):
            raise IllegalActionError(error)
        state = self.state
        if isinstance(move, ChanceOutcome):
            assert state.awaiting_chance is not None
            handler = state.variant.handlers[type(state.awaiting_chance)]
            handler.resolve(state, move)
            state.awaiting_chance = None
        else:
            state.variant.handlers[type(move)].apply(state, move)
        state.log.append(move)

        # Only the current player can win. Someone who reaches the target on
        # another player's turn, say by being handed the Longest Route, is
        # caught here once `EndTurn` makes them current.
        if state.phase is not Phase.SETUP:
            current = state.current_player.color
            if state.victory_points(current) >= state.rules.victory_points_to_win:
                state.winner = current
                state.phase = Phase.GAME_OVER

        if self.auto_chance and state.phase is Phase.CHANCE:
            self.apply(self.sample_chance())

    def _error(self, move: Action | ChanceOutcome) -> str | None:
        """Return why a move can't be applied now, or None if it can."""
        state = self.state
        if state.phase is Phase.GAME_OVER:
            return "the game is over"
        if isinstance(move, ChanceOutcome):
            if state.awaiting_chance is None:
                return "nothing is waiting for chance"
            if move not in dict(self.chance_outcomes()):
                return f"{move} can't happen now"
            return None
        handler = state.variant.handlers.get(type(move))
        if handler is None:
            return f"{state.variant.name} has no {type(move).__name__} action"
        if not state.is_playing(move.player):
            return f"{move.player} is not playing"
        current = state.current_player.color
        if not handler.anyone_may_act and move.player != current:
            return f"it is {current}'s turn"
        return handler.error(state, move)
