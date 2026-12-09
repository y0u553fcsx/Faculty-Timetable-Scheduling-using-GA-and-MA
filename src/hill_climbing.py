"""Hill climbing for faculty timetabling.

local_search is used inside the memetic algorithm.
hill_climbing runs the same local search on its own, as a third method.
"""

import random
import time
from src.fitness import evaluate
from src.genetic_algorithm import Individual, mutate, random_timetable


def score(inst, tt):
    """Wrap a timetable in an Individual, which holds its hard, soft and penalty."""
    hard, soft = evaluate(inst, tt)
    return Individual(tt, hard, soft)


def local_search(inst, ind, rng, tries):
    """Try `tries` small random changes and keep each one that is not worse."""
    for k in range(tries):
        if ind.penalty == 0:
            break
        new = score(inst, mutate(inst, ind.tt, rng))
        if new.penalty <= ind.penalty:
            ind = new
    return ind


def hill_climbing(inst, time_limit=60, on_progress=None, seed=None):
    """Improve one random timetable until penalty is 0 or the time runs out.

    Returns (best timetable, stats).
    """
    rng = random.Random(seed)  # same seed = same run
    start = time.time()
    best = score(inst, random_timetable(inst, rng))
    tries = 0
    clash_free_time = None
    history = [best.penalty]  # penalty after every 1000 tries, for the plot

    while best.penalty > 0 and time.time() - start < time_limit:
        best = local_search(inst, best, rng, 1000)
        tries += 1000
        history.append(best.penalty)

        if best.hard == 0 and clash_free_time is None:
            clash_free_time = time.time() - start
        if on_progress is not None:
            on_progress(tries, best.penalty)

    stats = {
        "penalty": best.penalty,
        "hard": best.hard,
        "soft": best.soft,
        "tries": tries,
        "time": time.time() - start,
        "clash_free_time": clash_free_time,
        "history": history,
    }
    return best.tt, stats
