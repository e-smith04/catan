from collections.abc import Mapping
from dataclasses import dataclass, fields
from types import MappingProxyType

from catan.enums import BuildingType, DevelopmentCard, HexType, Resource


@dataclass(frozen=True)
class _ReadOnly:
    """A frozen dataclass whose mapping fields are read-only copies.

    Freezing a dataclass stops its fields being reassigned, not its mappings
    being changed; copying them also cuts them loose from the caller's dicts.
    A subclass defining its own `__post_init__` must call this one.
    """

    def __post_init__(self) -> None:
        for field in fields(self):
            value = getattr(self, field.name)
            if isinstance(value, Mapping):
                object.__setattr__(self, field.name, MappingProxyType(dict(value)))


@dataclass(frozen=True)
class PieceRules(_ReadOnly):
    """The rules for a piece placed on the board: a road, settlement or city.

    Attributes:
        cost: Resources paid to build one.
        per_player: How many each player has; no more can be built.
    """

    cost: Mapping[Resource, int]
    per_player: int


@dataclass(frozen=True)
class BuildingRules(PieceRules):
    """The rules for a building: a settlement or city on an intersection.

    Attributes:
        victory_points: Victory points each one is worth.
        production: Resource cards each one collects from a producing hex.
    """

    victory_points: int
    production: int


@dataclass(frozen=True)
class DevelopmentCardRules(_ReadOnly):
    """The rules for development cards.

    Attributes:
        cost: Resources paid to build one.
        deck: Cards of each type in the deck at the start.
        road_building_roads: Roads built at no cost by a Road Building card.
        invention_resources: Resource cards taken from the supply by an
            Invention card.
    """

    cost: Mapping[Resource, int]
    deck: Mapping[DevelopmentCard, int]
    road_building_roads: int
    invention_resources: int


@dataclass(frozen=True)
class TradeRules(_ReadOnly):
    """The rules for trading with the supply.

    Port trades use the ratio printed on each port; see `Port`.

    Attributes:
        general_ratio: Cards of one resource given to the supply for one card
            of another, without a port: 4 for 4:1.
    """

    general_ratio: int


@dataclass(frozen=True)
class BonusTileRules(_ReadOnly):
    """The rules for a bonus tile: the Longest Route or Largest Army.

    Attributes:
        minimum: Fewest continuous roads, or Knight cards played, that can
            hold the tile.
        victory_points: Victory points the tile is worth.
    """

    minimum: int
    victory_points: int


@dataclass(frozen=True)
class Rules(_ReadOnly):
    """The numbers a variant is played by, grouped by the piece they belong to.

    Each variant defines its own, and they can't be changed afterwards: the
    mappings are copied into read-only views when the rules are made.

    Attributes:
        hex_resources: Resource each type of hex produces; other types, such as
            the desert, produce nothing.
        robber_roll: Dice total on which no hex produces and the robber is
            activated instead.
        supply: Resource cards of each type in the supply at the start.
        road: Rules for roads.
        settlement: Rules for settlements.
        city: Rules for cities, which replace settlements.
        trade: Rules for trading with the supply.
        development_cards: Rules for development cards.
        longest_route: Rules for the Longest Route tile.
        largest_army: Rules for the Largest Army tile.
        victory_points_to_win: Victory points that win the game on your turn.
        hand_limit: Most resource cards a player may hold when a 7 is rolled
            without discarding.
    """

    hex_resources: Mapping[HexType, Resource]
    robber_roll: int
    supply: Mapping[Resource, int]
    road: PieceRules
    settlement: BuildingRules
    city: BuildingRules
    trade: TradeRules
    development_cards: DevelopmentCardRules
    longest_route: BonusTileRules
    largest_army: BonusTileRules
    victory_points_to_win: int
    hand_limit: int

    def building(self, building_type: BuildingType) -> BuildingRules:
        """Return the rules for buildings of building_type."""
        match building_type:
            case BuildingType.SETTLEMENT:
                return self.settlement
            case BuildingType.CITY:
                return self.city
