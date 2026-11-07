from collections.abc import Mapping
from dataclasses import dataclass
from types import MappingProxyType
from typing import Any

from catan.board import Board, RobberStart
from catan.game import Action, Handler
from catan.map import Map, MapComponents
from catan.rules import Rules


@dataclass(frozen=True)
class Variant:
    """A way to play CATAN: the map's pieces, the rules, and who can play.

    The rules come in two parts: the numbers, such as costs and points, and
    the handlers, which say when each kind of action may be taken and what
    it does. An expansion keeps the base game's handlers it plays by,
    replaces those it changes, and adds handlers for its own actions.

    Attributes:
        name: Name of the variant as published.
        map_components: Pieces the map is built from.
        rules: Numbers the variant is played by.
        handlers: Handler for each kind of action the variant allows, in the
            order `Game.legal_actions` lists their actions.
        player_counts: Numbers of players the variant is for.
        robber_start: Where the robber starts, or None to leave it off the
            board until it is first moved.
    """

    name: str
    map_components: MapComponents
    rules: Rules
    handlers: Mapping[type[Action], Handler[Any]]
    player_counts: range
    robber_start: RobberStart | None = None

    def __post_init__(self) -> None:
        if self.robber_start is not None:
            self.robber_start.check(self.map_components)
        object.__setattr__(self, "handlers", MappingProxyType(dict(self.handlers)))

    def starting_board(self, map: Map) -> Board:
        """Return an empty board on map, with the robber where it starts."""
        start = self.robber_start
        return Board(map, None if start is None else start(map))
