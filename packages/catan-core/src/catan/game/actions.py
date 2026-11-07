from dataclasses import dataclass

from catan.enums import Color, DevelopmentCard, Resource
from catan.grid import Edge, Hex, Vertex


@dataclass(frozen=True, slots=True)
class Action:
    """Something a player chooses to do; each kind of action is a subclass.

    Actions hold only the player's choices. What chance decides, such as the
    dice, comes after as a `ChanceOutcome`.

    Attributes:
        player: Player taking the action.
    """

    player: Color


@dataclass(frozen=True, slots=True)
class Roll(Action):
    """Roll the dice to start the turn; a `RolledDice` outcome follows.

    Attributes:
        player: Player rolling.
    """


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
    """Build a development card; a `DrawnCard` outcome follows.

    Attributes:
        player: Player building.
    """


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

    With a victim, a `StolenCard` outcome follows.

    Attributes:
        player: Player moving the robber.
        hex: Where the robber goes.
        victim: Player robbed; required if anyone beside hex has cards.
    """

    hex: Hex
    victim: Color | None = None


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
class OfferTrade(Action):
    """Offer the other players a trade of resource cards.

    Only the current player may offer, in the Action phase. The others then
    accept or decline, and the offer stays open until the current player
    confirms it with someone who accepted or withdraws it.

    Attributes:
        player: Player offering.
        give: Resource cards offered, one entry per card, sorted.
        take: Resource cards asked for in return, one entry per card, sorted.
    """

    give: tuple[Resource, ...]
    take: tuple[Resource, ...]

    def __post_init__(self) -> None:
        object.__setattr__(self, "give", tuple(sorted(self.give)))
        object.__setattr__(self, "take", tuple(sorted(self.take)))


@dataclass(frozen=True, slots=True)
class AcceptTrade(Action):
    """Accept the open trade offer as it stands.

    Attributes:
        player: Player accepting; must hold the cards asked for.
    """


@dataclass(frozen=True, slots=True)
class DeclineTrade(Action):
    """Decline the open trade offer.

    Attributes:
        player: Player declining.
    """


@dataclass(frozen=True, slots=True)
class ConfirmTrade(Action):
    """Carry out the open trade offer with a player who accepted it.

    Attributes:
        player: Player who made the offer.
        partner: Player who accepted, to trade with.
    """

    partner: Color


@dataclass(frozen=True, slots=True)
class WithdrawTrade(Action):
    """Withdraw the open trade offer without trading.

    Attributes:
        player: Player who made the offer.
    """


@dataclass(frozen=True, slots=True)
class EndTurn(Action):
    """Pass the turn to the next player.

    Attributes:
        player: Player ending their turn.
    """


@dataclass(frozen=True, slots=True)
class ChanceOutcome:
    """Something chance decides after an action; each kind is a subclass.

    Outcomes belong to no player. By default the game samples them itself as
    soon as they're due; otherwise they're applied like actions, such as to
    record a roll made with real dice. See `Game.chance_outcomes`.
    """


@dataclass(frozen=True, slots=True)
class RolledDice(ChanceOutcome):
    """The dice rolled after `Roll`.

    Attributes:
        dice: Each die's value.
    """

    dice: tuple[int, int]


@dataclass(frozen=True, slots=True)
class DrawnCard(ChanceOutcome):
    """The development card drawn after `BuildDevelopmentCard`.

    Attributes:
        card: Card drawn; None in the view of anyone but the player drawing.
    """

    card: DevelopmentCard | None


@dataclass(frozen=True, slots=True)
class StolenCard(ChanceOutcome):
    """The resource card stolen after `ActivateRobber` names a victim.

    Attributes:
        card: Card stolen; None in the view of anyone but the thief and the
            victim.
    """

    card: Resource | None
