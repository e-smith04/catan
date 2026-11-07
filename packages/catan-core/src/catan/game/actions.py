from dataclasses import dataclass

from catan.enums import Color, DevelopmentCard, Resource
from catan.grid import Edge, Hex, Vertex


@dataclass(frozen=True, slots=True)
class Action:
    """Something a player does; each kind of action is a subclass.

    Fields documented as random outcomes may be left as None for the game to
    fill in when the action is applied; pass them to mirror a game played
    with real dice and cards.
    The game's log stores actions with every outcome filled, so replaying it
    reproduces the game exactly.

    Attributes:
        player: Player taking the action.
    """

    player: Color


@dataclass(frozen=True, slots=True)
class Roll(Action):
    """Roll the dice to start the turn.

    Attributes:
        player: Player rolling.
        dice: Each die's value, or None to have the game roll.
    """

    dice: tuple[int, int] | None = None


@dataclass(frozen=True, slots=True)
class BuildRoad(Action):
    """Build a road; free during setup and Road Building.

    Attributes:
        player: Player building.
        edge: Where to build.
    """

    edge: Edge


@dataclass(frozen=True, slots=True)
class BuildSettlement(Action):
    """Build a settlement; free during setup.

    Attributes:
        player: Player building.
        vertex: Where to build.
    """

    vertex: Vertex


@dataclass(frozen=True, slots=True)
class BuildCity(Action):
    """Upgrade a settlement to a city.

    Attributes:
        player: Player building.
        vertex: Settlement to upgrade.
    """

    vertex: Vertex


@dataclass(frozen=True, slots=True)
class BuildDevelopmentCard(Action):
    """Build a development card, drawing the top card of the deck.

    Attributes:
        player: Player building.
        card: Card drawn, or None to draw from the game's shuffled deck.
    """

    card: DevelopmentCard | None = None


@dataclass(frozen=True, slots=True)
class PlayKnight(Action):
    """Play a Knight card, then activate the robber.

    Attributes:
        player: Player playing the card.
    """


@dataclass(frozen=True, slots=True)
class PlayRoadBuilding(Action):
    """Play Road Building, then build free roads.

    Attributes:
        player: Player playing the card.
    """


@dataclass(frozen=True, slots=True)
class PlayInvention(Action):
    """Play Invention, taking resources from the supply.

    Attributes:
        player: Player playing the card.
        cards: Resource cards taken, one entry per card, sorted; they may repeat.
    """

    cards: tuple[Resource, ...]

    def __post_init__(self) -> None:
        object.__setattr__(self, "cards", tuple(sorted(self.cards)))


@dataclass(frozen=True, slots=True)
class PlayMonopoly(Action):
    """Play Monopoly, taking every card of one resource from the others.

    Attributes:
        player: Player playing the card.
        resource: Resource claimed.
    """

    resource: Resource


@dataclass(frozen=True, slots=True)
class Discard(Action):
    """Discard half a hand larger than the hand limit after the robber roll.

    Attributes:
        player: Player discarding.
        cards: Resource cards returned to the supply, one entry per card,
            sorted; half the hand, rounded down.
    """

    cards: tuple[Resource, ...]

    def __post_init__(self) -> None:
        object.__setattr__(self, "cards", tuple(sorted(self.cards)))


@dataclass(frozen=True, slots=True)
class ActivateRobber(Action):
    """Activate the robber: move it to a new hex and steal from a player beside it.

    Attributes:
        player: Player moving the robber.
        hex: Where the robber goes.
        victim: Player robbed; required if anyone beside hex has cards.
        card: Resource card stolen, or None to have the game pick at random.
    """

    hex: Hex
    victim: Color | None = None
    card: Resource | None = None


@dataclass(frozen=True, slots=True)
class TradeWithSupply(Action):
    """Trade resource cards with the supply for one card of another resource.

    The number given is the best ratio the player has: a 2:1 port for give,
    a 3:1 port, or the general trade.

    Attributes:
        player: Player trading.
        give: Resource given to the supply.
        take: Resource taken from the supply; must differ from give.
    """

    give: Resource
    take: Resource


@dataclass(frozen=True, slots=True)
class EndTurn(Action):
    """Pass the turn to the next player.

    Attributes:
        player: Player ending their turn.
    """
