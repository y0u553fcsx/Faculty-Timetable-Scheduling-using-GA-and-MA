"""Hill climbing for faculty timetabling.

local_search is used inside the memetic algorithm.
hill_climbing runs the same local search on its own, as a third method.
"""

import time
from timetable import penalty, random_move, random_timetable


def local_search(timetable, inst, tries):
    """Try `tries` small random moves and keep each one that is not worse."""
    score = penalty(timetable, inst)[0]
    for k in range(tries):
        new = random_move(timetable, inst)
        new_score = penalty(new, inst)[0]
        if new_score <= score:
            timetable = new
            score = new_score
        if score == 0:
            break
    return timetable


def hill_climbing(inst, time_limit=60, on_progress=None):
    """Improve one random timetable until penalty is 0 or the time runs out.

    Returns (best timetable, stats).
    """
    start = time.time()
    timetable = random_timetable(inst)
    total, hard, soft = penalty(timetable, inst)
    tries = 0
    clash_free_time = None

    while total > 0 and time.time() - start < time_limit:
        timetable = local_search(timetable, inst, 1000)
        tries += 1000
        total, hard, soft = penalty(timetable, inst)

        if hard == 0 and clash_free_time is None:
            clash_free_time = time.time() - start
        if on_progress is not None:
            on_progress(tries, total)

    stats = {
        "penalty": total,
        "hard": hard,
        "soft": soft,
        "tries": tries,
        "time": time.time() - start,
        "clash_free_time": clash_free_time,
    }
    return timetable, stats
