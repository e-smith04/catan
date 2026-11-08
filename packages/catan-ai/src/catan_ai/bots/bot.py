from abc import ABC, abstractmethod
from collections.abc import Sequence

from catan.game import Action, PlayerView


class Bot(ABC):
    """A player that chooses its own moves from what it can see."""

    @abstractmethod
    def choose(self, view: PlayerView, actions: Sequence[Action]) -> Action:
        """Return the action to take.

        Args:
            view: What the bot can know about the game.
            actions: The bot's legal actions, from `Game.legal_actions`.
        """
