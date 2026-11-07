from __future__ import annotations

from abc import ABC, abstractmethod
from collections.abc import Iterable
from typing import TYPE_CHECKING, ClassVar

from catan.game.actions import Action

if TYPE_CHECKING:
    from catan.game.state import GameState


class Handler[A: Action](ABC):
    """The rules for one kind of action: when it may be taken and what it does.

    A variant maps each kind of action it allows to a handler. `Game` checks
    the things every action shares: that the game isn't over, the player is
    playing, and it is their turn unless `anyone_may_act`. The handler checks
    and carries out the rest.

    Attributes:
        anyone_may_act: Whether players may take the action out of turn.
    """

    anyone_may_act: ClassVar[bool] = False

    @abstractmethod
    def candidates(self, state: GameState) -> Iterable[A]:
        """Return the actions of this kind worth checking now.

        Each must still pass `error` to be legal. Random outcomes are left
        unset, so each choice appears once. A kind with too many choices to
        list, such as a trade offer, may return none.
        """

    @abstractmethod
    def error(self, state: GameState, action: A) -> str | None:
        """Return why action can't be taken now, or None if it can."""

    @abstractmethod
    def apply(self, state: GameState, action: A) -> A:
        """Carry out action, which `error` has allowed.

        Returns:
            The action with random outcomes filled in.
        """
