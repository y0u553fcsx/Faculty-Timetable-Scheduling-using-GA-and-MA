"""Problem model for faculty timetabling.

A timetable assigns each course session to a (day, slot, room).
Hard constraints (must be zero for a valid timetable):
  - a lecturer teaches at most one class per time slot
  - a student group attends at most one class per time slot
  - a room hosts at most one class per time slot
  - room capacity >= class size
"""

import json


def load_instance(path):
    """Load a problem instance (days, slots, rooms, courses) from a JSON file."""
    with open(path, encoding="utf-8") as f:
        return json.load(f)


def count_clashes(timetable, instance):
    """Return the number of hard-constraint violations in a timetable.

    TODO: implement.
    """
    raise NotImplementedError


def fitness(timetable, instance):
    """Score a timetable (higher is better). TODO: implement."""
    raise NotImplementedError
