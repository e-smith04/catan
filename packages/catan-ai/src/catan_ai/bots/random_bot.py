import random
from collections.abc import Sequence

from catan.game import Action, PlayerView

from catan_ai.bots.bot import Bot


class RandomBot(Bot):
    """A bot that picks any of its legal actions at random.

    Attributes:
        rng: Source of its choices.
    """

    def __init__(self, rng: random.Random | None = None) -> None:
        """Set up the bot.

        Args:
            rng: Source of its choices; a fresh one if None.
        """
        self.rng = rng or random.Random()

    def choose(self, view: PlayerView, actions: Sequence[Action]) -> Action:
        """Return one of actions, each equally likely.

        Raises:
            ValueError: If actions is empty.
        """
        if not actions:
            raise ValueError("there are no actions to choose from")
        return self.rng.choice(actions)
