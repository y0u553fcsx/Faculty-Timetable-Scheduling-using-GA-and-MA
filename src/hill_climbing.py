"""Hill climbing local search for faculty timetabling.

Used two ways (Phase I, Algorithm 3):
  1. as LocalSearch inside the memetic algorithm (a fixed number of tries L), and
  2. on its own as a third method, run until penalty 0 or the time limit.

Moves: change the slot of one class, change the room of one class,
or swap the slots of two classes. A move is kept only if it does not make
the penalty worse. Only classes that can clash with the moved class are
rechecked, so each try is cheap.
"""


def local_search(timetable, instance, tries):
    """Apply up to `tries` hill-climbing moves to one timetable.

    Returns the improved timetable. Stops early if the penalty reaches 0.

    TODO: implement.
    """
    raise NotImplementedError


def hill_climbing(instance, time_limit=60, on_progress=None):
    """Run hill climbing on its own from one random timetable.

    Runs until the penalty is 0 or `time_limit` seconds have passed.
    on_progress(step, best_penalty) lets the GUI show progress.
    Returns (best_timetable, stats).

    TODO: implement.
    """
    raise NotImplementedError
