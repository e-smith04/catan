from matplotlib.typing import RGBColorType

from catan.enums import Color, HexType, Resource

# Every color the plots use. A new hex type, resource or player color needs a
# color here.

INK: RGBColorType = "#7a6440"
RED_INK: RGBColorType = "#b3261e"
BLANK_FILL: RGBColorType = "#f2e3b8"
FRAME_FILL: RGBColorType = "#7fb2d6"
FRAME_INK: RGBColorType = "#4f86ad"
DISC_FILL: RGBColorType = "#fbf5e6"
ROBBER_FILL: RGBColorType = "#3d3a36"

HEX_FILL: dict[HexType, RGBColorType] = {
    HexType.HILLS: "#c8734a",
    HexType.FOREST: "#4f8a3c",
    HexType.PASTURE: "#a5cf6b",
    HexType.FIELDS: "#e8c547",
    HexType.MOUNTAINS: "#9a9a9a",
    HexType.DESERT: "#e6d5a8",
}

RESOURCE_FILL: dict[Resource, RGBColorType] = {
    Resource.BRICK: "#c8734a",
    Resource.WOOD: "#4f8a3c",
    Resource.WOOL: "#a5cf6b",
    Resource.WHEAT: "#e8c547",
    Resource.ORE: "#9a9a9a",
}

PLAYER_FILL: dict[Color, RGBColorType] = {
    Color.RED: "#c62828",
    Color.BLUE: "#1f5fae",
    Color.WHITE: "#f7f5ef",
    Color.ORANGE: "#ec8a2d",
}
