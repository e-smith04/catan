from __future__ import annotations

from abc import ABC, abstractmethod
from collections.abc import Iterable
from fractions import Fraction
from typing import TYPE_CHECKING, ClassVar

from catan.game.actions import Action, ChanceOutcome

if TYPE_CHECKING:
    from catan.game.state import GameState


class Handler[A: Action](ABC):
    """The rules for one kind of action: when it may be taken and what it does.

    A variant maps each kind of action it allows to a handler. `Game` checks
    the things every action shares: that the game isn't over, the player is
    playing, and it is their turn unless `anyone_may_act`. The handler checks
    and carries out the rest.

    An action that chance must finish, such as a roll, sets
    `GameState.awaiting_chance` to itself in `apply`. Its handler then lists
    what chance can decide in `outcomes` and carries it out in `resolve`.

    Attributes:
        anyone_may_act: Whether players may take the action out of turn.
    """

    anyone_may_act: ClassVar[bool] = False

    @abstractmethod
    def candidates(self, state: GameState) -> Iterable[A]:
        """Return the actions of this kind worth checking now.

        Each must still pass `error` to be legal. A kind with too many choices
        to list, such as a trade offer, may return none.
        """

    @abstractmethod
    def error(self, state: GameState, action: A) -> str | None:
        """Return why action can't be taken now, or None if it can."""

    @abstractmethod
    def apply(self, state: GameState, action: A) -> None:
        """Carry out action, which `error` has allowed."""

    def outcomes(self, state: GameState) -> Iterable[tuple[ChanceOutcome, Fraction]]:
        """Return what chance can decide for the awaiting action, with each's odds.

        Only asked while this handler's action awaits chance; handlers whose
        actions never do keep this default.
        """
        return ()

    def resolve(self, state: GameState, outcome: ChanceOutcome) -> None:
        """Carry out an outcome from `outcomes` for the awaiting action."""
        raise NotImplementedError(f"{type(self).__name__} awaits no chance")
