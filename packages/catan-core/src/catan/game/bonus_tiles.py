from collections.abc import Mapping

from catan.enums import Color


def longest_route_holder(
    lengths: Mapping[Color, int], holder: Color | None, minimum: int
) -> Color | None:
    """Return who holds the Longest Route after a road is built or a route is broken.

    The holder keeps it while tied for longest. If their route is broken and
    others tie for longest, nobody holds it until one player alone has the
    longest.

    Args:
        lengths: Roads in each player's longest continuous route.
        holder: Current holder, if any.
        minimum: Fewest continuous roads that can hold it.
    """
    best = max(lengths.values(), default=0)
    if best < minimum:
        return None
    if holder is not None and lengths[holder] == best:
        return holder
    leaders = [c for c, length in lengths.items() if length == best]
    return leaders[0] if len(leaders) == 1 else None


def largest_army_holder(
    knights: Mapping[Color, int], holder: Color | None, minimum: int
) -> Color | None:
    """Return who holds the Largest Army after a Knight card is played.

    A challenger must play more Knight cards than the holder to take it.
    Unlike the Longest Route, a tie never returns it to the supply: Knight
    counts only rise, one card at a time, so the army is never lost.

    Args:
        knights: Knight cards each player has played.
        holder: Current holder, if any.
        minimum: Fewest Knight cards that can hold it.
    """
    best = max(knights.values(), default=0)
    if best < minimum or (holder is not None and knights[holder] == best):
        return holder
    leaders = [c for c, count in knights.items() if count == best]
    return leaders[0] if len(leaders) == 1 else holder
