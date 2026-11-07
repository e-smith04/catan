from enum import StrEnum


class Phase(StrEnum):
    """What the game is waiting for.

    Attributes:
        SETUP: Starting placements, a settlement then a road, in snake order.
        PRODUCTION: The current player to roll, or play a development card first.
        DISCARD: Players holding more resource cards than the hand limit to
            discard after the robber roll.
        ACTIVATE_ROBBER: The current player to move the robber and steal.
        ACTION: The current player to trade, build, play a development card
            or end the turn.
        ROAD_BUILDING: The current player to build free roads.
        GAME_OVER: Nothing; someone has won.
    """

    SETUP = "setup"
    PRODUCTION = "production"
    DISCARD = "discard"
    ACTIVATE_ROBBER = "activate_robber"
    ACTION = "action"
    ROAD_BUILDING = "road_building"
    GAME_OVER = "game_over"
