import math
from collections import defaultdict


HARD_WEIGHT = 100


def evaluate(inst, tt):
    """Calculate the hard and soft violations of a timetable."""

    events = inst["events"]
    rooms = inst["rooms"]
    spd = inst["slots_per_day"]
    days = inst["days"]

    # Make sure every event has an assigned slot and room.
    if len(tt) != len(events):
        raise ValueError(
            f"Timetable must contain {len(events)} entries, "
            f"but got {len(tt)}."
        )

    if spd <= 0 or days <= 0:
        raise ValueError("Days and slots_per_day must be greater than zero.")

    cap_soft = inst.get("capacity_soft", False)

    # Keep track of occupied teachers, groups and rooms.
    seen_teacher = set()
    seen_group = set()
    seen_room = set()

    # Store the occupied slots of each student group.
    group_slots = defaultdict(set)

    hard = 0
    soft = 0

    # Check every event in the timetable.
    for e, (slot, room) in enumerate(tt):

        # Check that the assigned slot and room are valid.
        if not isinstance(slot, int) or not 0 <= slot < days * spd:
            raise ValueError(f"Invalid slot {slot} for event {e}.")

        if not isinstance(room, int) or not 0 <= room < len(rooms):
            raise ValueError(f"Invalid room {room} for event {e}.")

        ev = events[e]

        # HARD: A teacher cannot teach two classes at the same time.
        key = (ev["teacher"], slot)

        if key in seen_teacher:
            hard += 1
        else:
            seen_teacher.add(key)

        # HARD: A room cannot be used by two classes at the same time.
        key = (room, slot)

        if key in seen_room:
            hard += 1
        else:
            seen_room.add(key)

        # HARD: A student group cannot attend two classes at the same time.
        for group in ev["groups"]:
            key = (group, slot)

            if key in seen_group:
                hard += 1
            else:
                seen_group.add(key)
                group_slots[group].add(slot)

        # Check whether the room has enough capacity.
        if rooms[room]["capacity"] < ev["students"]:
            if cap_soft:
                soft += 1
            else:
                hard += 1

        # HARD: The event cannot be scheduled in an unavailable slot.
        if slot in ev["unavail"]:
            hard += 1

        # SOFT: The event should be scheduled in a preferred slot.
        if ev["preferred"] is not None:
            if slot not in ev["preferred"]:
                soft += 1

    # Calculate gaps and daily balance for each student group.
    for slots in group_slots.values():

        by_day = defaultdict(list)

        # Separate the group's classes by day.
        for slot in slots:
            day = slot // spd
            time = slot % spd
            by_day[day].append(time)

        # Calculate the maximum balanced number of classes per day.
        daily_limit = math.ceil(len(slots) / days)

        for periods in by_day.values():

            # SOFT: Count empty slots between the first and last class.
            gaps = (max(periods) - min(periods) + 1) - len(periods)
            soft += gaps

            # SOFT: Penalize too many classes on the same day.
            excess = max(0, len(periods) - daily_limit)
            soft += excess

    return hard, soft


def penalty(hard, soft):
    """Calculate the total penalty using the hard and soft violations."""

    return HARD_WEIGHT * hard + soft


def total_penalty(inst, tt):
    """Return the total penalty of a timetable."""

    hard, soft = evaluate(inst, tt)

    return penalty(hard, soft)

