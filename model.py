"""Core model for the F1 pit strategy simulator (Las Vegas 2026).

Model:
    lap time   = base + compound offset + deg_rate * tyre_age
    race time  = sum of all lap times + pit_loss * number_of_stops
Rules:
    - stints must add up to the race distance
    - at least two different dry compounds must be used
"""

from itertools import product

COMPOUNDS = ["SOFT", "MEDIUM", "HARD"]

# Made-up starting numbers: (offset in seconds, degradation in seconds per lap).
# Softs are fastest when new but wear fastest; hards are slowest but last longest.
DEFAULT_PARAMS = {
    "SOFT": (-0.8, 0.12),
    "MEDIUM": (-0.3, 0.07),
    "HARD": (0.0, 0.04),
}


def lap_time(base: float, offset: float, deg_rate: float, tyre_age: int) -> float:
    """Return the lap time in seconds for a tyre that is tyre_age laps old.

    >>> lap_time(95.0, -0.5, 0.1, 10)
    95.5
    """
    return base + offset + deg_rate * tyre_age


def stint_time(base: float, offset: float, deg_rate: float, laps: int) -> float:
    """Return the total time for one stint of `laps` laps on fresh tyres.

    Adds up lap_time for tyre ages 1, 2, ..., laps.
    >>> round(stint_time(95.0, 0.0, 0.1, 3), 2)
    285.6
    """
    return sum(lap_time(base, offset, deg_rate, age) for age in range(1, laps + 1))


def race_time(strategy: list[tuple[str, int]], params: dict, pit_loss: float,
              base: float) -> float:
    """Return the total race time for a strategy, including pit stops.

    strategy: list of stints, e.g. [("MEDIUM", 20), ("HARD", 30)]
    params: compound -> (offset, deg_rate)
    """
    total = 0.0
    for compound, laps in strategy:
        offset, deg_rate = params[compound]
        total += stint_time(base, offset, deg_rate, laps)
    stops = len(strategy) - 1
    return total + stops * pit_loss


def is_legal(strategy: list[tuple[str, int]], total_laps: int,
             min_stint: int = 5) -> bool:
    """Return True if the strategy covers exactly total_laps, uses at least
    two different compounds, and has no stint shorter than min_stint laps.

    >>> is_legal([("MEDIUM", 20), ("HARD", 30)], 50)
    True
    >>> is_legal([("HARD", 20), ("HARD", 30)], 50)
    False
    """
    laps_ok = sum(laps for _, laps in strategy) == total_laps
    compounds_ok = len({compound for compound, _ in strategy}) >= 2
    stints_ok = all(laps >= min_stint for _, laps in strategy)
    return laps_ok and compounds_ok and stints_ok


def all_strategies(total_laps: int, max_stops: int = 2) -> list[list[tuple[str, int]]]:
    """Return every legal strategy with 1 to max_stops pit stops."""
    strategies = []
    for stops in range(1, max_stops + 1):
        stints = stops + 1
        for compounds in product(COMPOUNDS, repeat=stints):
            for lengths in _splits(total_laps, stints):
                strategy = list(zip(compounds, lengths))
                if is_legal(strategy, total_laps):
                    strategies.append(strategy)
    return strategies


def _splits(total: int, parts: int) -> list[tuple[int, ...]]:
    """Return every way to split `total` laps into `parts` positive stint lengths."""
    if parts == 1:
        return [(total,)]
    result = []
    for first in range(1, total - parts + 2):
        for rest in _splits(total - first, parts - 1):
            result.append((first,) + rest)
    return result


def best_strategies(total_laps: int, params: dict, pit_loss: float, base: float,
                    top_n: int = 5) -> list[tuple[list[tuple[str, int]], float]]:
    """Try every legal 1-stop and 2-stop strategy; return the top_n fastest
    as (strategy, race_time) pairs, fastest first."""
    scored = [(s, race_time(s, params, pit_loss, base))
              for s in all_strategies(total_laps)]
    scored.sort(key=lambda pair: pair[1])
    return scored[:top_n]


def describe(strategy: list[tuple[str, int]]) -> str:
    """Return a readable label, e.g. 'MEDIUM 20 → HARD 30'."""
    return " → ".join(f"{compound} {laps}" for compound, laps in strategy)


if __name__ == "__main__":
    import doctest
    doctest.testmod(verbose=False)
    print(lap_time(95.0, -0.5, 0.1, 10))
    for strategy, t in best_strategies(50, DEFAULT_PARAMS, 20.0, 95.0):
        print(f"{describe(strategy):35s} {t:.1f} s")