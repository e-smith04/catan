from enum import StrEnum


class Resource(StrEnum):
    """A type of resource card."""

    BRICK = "brick"
    WOOD = "wood"
    WOOL = "wool"
    WHEAT = "wheat"
    ORE = "ore"


class HexType(StrEnum):
    """A type of hex on the board."""

    HILLS = "hills"
    FOREST = "forest"
    PASTURE = "pasture"
    FIELDS = "fields"
    MOUNTAINS = "mountains"
    DESERT = "desert"


class DevelopmentCard(StrEnum):
    """A type of development card."""

    KNIGHT = "knight"
    VICTORY_POINT = "victory_point"
    ROAD_BUILDING = "road_building"
    INVENTION = "invention"
    MONOPOLY = "monopoly"


class Color(StrEnum):
    """A player's piece color; the base game has one per seat."""

    RED = "red"
    BLUE = "blue"
    WHITE = "white"
    ORANGE = "orange"


class BuildingType(StrEnum):
    """A type of building placed on a vertex."""

    SETTLEMENT = "settlement"
    CITY = "city"
