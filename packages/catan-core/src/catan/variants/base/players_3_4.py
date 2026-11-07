from collections.abc import Mapping
from types import MappingProxyType
from typing import Any

from catan.board import OnHexType
from catan.enums import DevelopmentCard, HexType, Resource
from catan.game import (
    AcceptTrade,
    Action,
    ActivateRobber,
    BuildCity,
    BuildDevelopmentCard,
    BuildRoad,
    BuildSettlement,
    ConfirmTrade,
    DeclineTrade,
    Discard,
    EndTurn,
    Handler,
    OfferTrade,
    PlayInvention,
    PlayKnight,
    PlayMonopoly,
    PlayRoadBuilding,
    Roll,
    TradeWithSupply,
    WithdrawTrade,
)
from catan.game.handlers import (
    AcceptTradeHandler,
    ActivateRobberHandler,
    BuildCityHandler,
    BuildDevelopmentCardHandler,
    BuildRoadHandler,
    BuildSettlementHandler,
    ConfirmTradeHandler,
    DeclineTradeHandler,
    DiscardHandler,
    EndTurnHandler,
    OfferTradeHandler,
    PlayInventionHandler,
    PlayKnightHandler,
    PlayMonopolyHandler,
    PlayRoadBuildingHandler,
    RollHandler,
    TradeWithSupplyHandler,
    WithdrawTradeHandler,
)
from catan.grid import Edge, Hex
from catan.map import MapComponents, Port, Shape
from catan.rules import (
    BonusTileRules,
    BuildingRules,
    DevelopmentCardRules,
    PieceRules,
    Rules,
    TradeRules,
)
from catan.variants.variant import Variant

# Everything here follows the CATAN 6th edition rulebook


def _port(frame: Hex, hex: Hex, ratio: int, resource: Resource | None = None) -> Port:
    return Port(Edge((frame, hex)), ratio, resource)


# The 19 hexes row by row from the top, each row west to east.
_HEXES = (
    (Hex(0, -2), Hex(1, -2), Hex(2, -2)),
    (Hex(-1, -1), Hex(0, -1), Hex(1, -1), Hex(2, -1)),
    (Hex(-2, 0), Hex(-1, 0), Hex(0, 0), Hex(1, 0), Hex(2, 0)),
    (Hex(-2, 1), Hex(-1, 1), Hex(0, 1), Hex(1, 1)),
    (Hex(-2, 2), Hex(-1, 2), Hex(0, 2)),
)

BASE_MAP_COMPONENTS = MapComponents(
    shape=Shape(hex for row in _HEXES for hex in row),
    hex_types={
        HexType.HILLS: 3,
        HexType.FOREST: 4,
        HexType.PASTURE: 4,
        HexType.FIELDS: 4,
        HexType.MOUNTAINS: 3,
        HexType.DESERT: 1,
    },
    # Discs A to R.
    discs=(5, 2, 6, 3, 8, 10, 9, 12, 11, 4, 8, 10, 9, 4, 5, 6, 3, 11),
    # The six sea frame pieces as the rulebook shows them assembled, clockwise
    # from the top-left corner, with the ports printed on them. The pieces
    # alternate between two ports and one.
    frame_pieces=(
        (
            _port(Hex(0, -3), Hex(0, -2), 3),
            _port(Hex(2, -3), Hex(1, -2), 2, Resource.WOOL),
        ),
        (_port(Hex(3, -2), Hex(2, -1), 3),),
        (
            _port(Hex(3, 0), Hex(2, 0), 3),
            _port(Hex(1, 2), Hex(1, 1), 2, Resource.BRICK),
        ),
        (_port(Hex(-1, 3), Hex(-1, 2), 2, Resource.WOOD),),
        (
            _port(Hex(-3, 3), Hex(-2, 2), 3),
            _port(Hex(-3, 1), Hex(-2, 1), 2, Resource.WHEAT),
        ),
        (_port(Hex(-2, -1), Hex(-1, -1), 2, Resource.ORE),),
    ),
)

BASE_RULES = Rules(
    hex_resources={
        HexType.HILLS: Resource.BRICK,
        HexType.FOREST: Resource.WOOD,
        HexType.PASTURE: Resource.WOOL,
        HexType.FIELDS: Resource.WHEAT,
        HexType.MOUNTAINS: Resource.ORE,
    },
    robber_roll=7,
    supply={resource: 19 for resource in Resource},
    road=PieceRules(cost={Resource.BRICK: 1, Resource.WOOD: 1}, per_player=15),
    settlement=BuildingRules(
        cost={
            Resource.BRICK: 1,
            Resource.WOOD: 1,
            Resource.WOOL: 1,
            Resource.WHEAT: 1,
        },
        per_player=5,
        victory_points=1,
        production=1,
    ),
    city=BuildingRules(
        cost={Resource.WHEAT: 2, Resource.ORE: 3},
        per_player=4,
        victory_points=2,
        production=2,
    ),
    trade=TradeRules(general_ratio=4),
    development_cards=DevelopmentCardRules(
        cost={Resource.WOOL: 1, Resource.WHEAT: 1, Resource.ORE: 1},
        deck={
            DevelopmentCard.KNIGHT: 14,
            DevelopmentCard.VICTORY_POINT: 5,
            DevelopmentCard.ROAD_BUILDING: 2,
            DevelopmentCard.INVENTION: 2,
            DevelopmentCard.MONOPOLY: 2,
        },
        road_building_roads=2,
        invention_resources=2,
    ),
    longest_route=BonusTileRules(minimum=5, victory_points=2),
    largest_army=BonusTileRules(minimum=3, victory_points=2),
    victory_points_to_win=10,
    hand_limit=7,
)

# The base game's actions, in the order `Game.legal_actions` lists them.
BASE_HANDLERS: Mapping[type[Action], Handler[Any]] = MappingProxyType(
    {
        Roll: RollHandler(),
        EndTurn: EndTurnHandler(),
        TradeWithSupply: TradeWithSupplyHandler(),
        OfferTrade: OfferTradeHandler(),
        AcceptTrade: AcceptTradeHandler(),
        DeclineTrade: DeclineTradeHandler(),
        ConfirmTrade: ConfirmTradeHandler(),
        WithdrawTrade: WithdrawTradeHandler(),
        BuildDevelopmentCard: BuildDevelopmentCardHandler(),
        PlayKnight: PlayKnightHandler(),
        PlayRoadBuilding: PlayRoadBuildingHandler(),
        PlayInvention: PlayInventionHandler(),
        PlayMonopoly: PlayMonopolyHandler(),
        BuildSettlement: BuildSettlementHandler(),
        BuildCity: BuildCityHandler(),
        BuildRoad: BuildRoadHandler(),
        Discard: DiscardHandler(),
        ActivateRobber: ActivateRobberHandler(),
    }
)

BASE_GAME = Variant(
    name="CATAN",
    map_components=BASE_MAP_COMPONENTS,
    rules=BASE_RULES,
    handlers=BASE_HANDLERS,
    player_counts=range(3, 5),
    robber_start=OnHexType(HexType.DESERT),
)
