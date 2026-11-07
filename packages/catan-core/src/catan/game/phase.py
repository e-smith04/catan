from enum import StrEnum


class Phase(StrEnum):
    """What the game is waiting for.

    Attributes:
        SETUP: Starting placements, a settlement then a road, in snake order.
        PRODUCTION: The current player to roll, or play a development card first.
        CHANCE: Chance to decide the dice, a drawn card or a stolen card.
        DISCARD: Players holding more resource cards than the hand limit to
            discard after the robber roll.
        ACTIVATE_ROBBER: The current player to move the robber and steal.
        ACTION: The current player to trade, build, play a development card
            or end the turn.
        TRADE: The other players to answer the current player's trade offer,
            and the current player to confirm it or withdraw it.
        ROAD_BUILDING: The current player to build free roads.
        GAME_OVER: Nothing; someone has won.
    """

    SETUP = "setup"
    PRODUCTION = "production"
    CHANCE = "chance"
    DISCARD = "discard"
    ACTIVATE_ROBBER = "activate_robber"
    ACTION = "action"
    TRADE = "trade"
    ROAD_BUILDING = "road_building"
    GAME_OVER = "game_over"
