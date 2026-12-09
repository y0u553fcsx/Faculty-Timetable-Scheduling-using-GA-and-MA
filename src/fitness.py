from collections import defaultdict
from itertools import combinations
import math


HARD_WEIGHT = 100


# ---------------------------------------------------------
# FITNESS EVALUATION
# ---------------------------------------------------------

def evaluate(inst, tt):
    """
    Calculate hard and soft violations.

    ITC-2007 hard constraints:
    1. Room occupancy.
    2. Teacher and curriculum conflicts.
    3. Period unavailability.
    4. Room constraints.

    ITC-2007 soft constraints:
    1. Room capacity.
    2. Minimum working days.
    3. Curriculum compactness.
    4. Room stability.

    Faculty datasets retain their own capacity and preference rules.
    """

    events = inst["events"]
    rooms = inst["rooms"]

    spd = inst["slots_per_day"]
    days = inst["days"]

    cap_soft = inst.get("capacity_soft", False)

    # -----------------------------------------------------
    # VALIDATION
    # -----------------------------------------------------

    if len(tt) != len(events):
        raise ValueError(
            f"Timetable must contain {len(events)} entries, "
            f"but got {len(tt)}."
        )

    if spd <= 0 or days <= 0:
        raise ValueError("Days and slots_per_day must be greater than zero.")

    if not rooms:
        raise ValueError("The instance must contain at least one room.")

    for e, assignment in enumerate(tt):

        if not isinstance(assignment, (tuple, list)) or len(assignment) != 2:
            raise ValueError(
                f"Event {e} must have a [slot, room] assignment."
            )

        slot, room = assignment

        if not isinstance(slot, int) or not 0 <= slot < days * spd:
            raise ValueError(f"Invalid slot {slot} for event {e}.")

        if not isinstance(room, int) or not 0 <= room < len(rooms):
            raise ValueError(f"Invalid room {room} for event {e}.")

    # -----------------------------------------------------
    # TRACK SCHEDULED EVENTS
    # -----------------------------------------------------

    hard = 0
    soft = 0

    # Events scheduled at each slot.
    events_by_slot = defaultdict(list)

    # Events using each room at each slot.
    room_occupancy = defaultdict(list)

    # Events belonging to each teacher at each slot.
    teacher_occupancy = defaultdict(list)

    # Events belonging to each curriculum at each slot.
    group_occupancy = defaultdict(list)

    # Course scheduling information.
    course_days = defaultdict(set)
    course_rooms = defaultdict(set)

    # Curriculum periods for compactness.
    group_periods = defaultdict(set)

    # Faculty group periods.
    faculty_group_slots = defaultdict(set)

    # -----------------------------------------------------
    # CHECK EACH EVENT
    # -----------------------------------------------------

    for e, (slot, room) in enumerate(tt):

        ev = events[e]

        course_id = ev["course"]
        teacher = ev["teacher"]
        groups = ev["groups"]

        students = ev["students"]

        # Store occupancy.
        events_by_slot[slot].append(e)
        room_occupancy[(room, slot)].append(e)
        teacher_occupancy[(teacher, slot)].append(e)

        for group in groups:

            group_occupancy[(group, slot)].append(e)

            group_periods[group].add(slot)

            faculty_group_slots[group].add(slot)

        # Store course days and rooms.
        day = slot // spd

        course_days[course_id].add(day)
        course_rooms[course_id].add(room)

        # -------------------------------------------------
        # HARD: ROOM CONSTRAINTS
        # -------------------------------------------------

        if room not in ev["rooms_ok"]:
            hard += 1

        # -------------------------------------------------
        # HARD: UNAVAILABILITY
        # -------------------------------------------------

        if slot in ev["unavail"]:
            hard += 1

        # -------------------------------------------------
        # CAPACITY
        # -------------------------------------------------

        overflow = max(0, students - rooms[room]["capacity"])

        if cap_soft:

            # ITC-2007: Capacity is a soft constraint.
            # Penalize the number of excess students.
            soft += overflow

        else:

            # Faculty: Capacity is a hard constraint.
            if overflow > 0:
                hard += 1

            # Faculty teacher preferences.
            if ev["preferred"] is not None:

                if slot not in ev["preferred"]:
                    soft += 1

    # -----------------------------------------------------
    # HARD: ROOM OCCUPANCY
    # -----------------------------------------------------

    for assigned_events in room_occupancy.values():

        if len(assigned_events) > 1:

            # Count every conflicting pair.
            hard += len(assigned_events) * (len(assigned_events) - 1) // 2

    # -----------------------------------------------------
    # HARD: TEACHER AND CURRICULUM CONFLICTS
    # -----------------------------------------------------

    # Count each conflicting pair only once, even if
    # the events share both a teacher and a curriculum.

    conflicting_pairs = set()

    for assigned_events in teacher_occupancy.values():

        if len(assigned_events) > 1:

            for first, second in combinations(assigned_events, 2):
                conflicting_pairs.add((min(first, second), max(first, second)))

    for assigned_events in group_occupancy.values():

        if len(assigned_events) > 1:

            for first, second in combinations(assigned_events, 2):
                conflicting_pairs.add((min(first, second), max(first, second)))

    hard += len(conflicting_pairs)

    # -----------------------------------------------------
    # ITC-2007 SOFT CONSTRAINTS
    # -----------------------------------------------------

    if cap_soft:

        # -------------------------------------------------
        # 1. MINIMUM WORKING DAYS
        # -------------------------------------------------

        courses = {
            course["id"]: course
            for course in inst["courses"]
        }

        for course_id, course in courses.items():

            required_days = course.get("min_days", 0)

            used_days = len(course_days[course_id])

            missing_days = max(0, required_days - used_days)

            soft += missing_days

        # -------------------------------------------------
        # 2. CURRICULUM COMPACTNESS
        # -------------------------------------------------

        for group, slots in group_periods.items():

            # Organize periods by day.
            by_day = defaultdict(set)

            for slot in slots:

                day = slot // spd
                period = slot % spd

                by_day[day].add(period)

            # A lecture is isolated if there is no
            # immediately adjacent lecture in its curriculum.

            for periods in by_day.values():

                for period in periods:

                    has_previous = period - 1 in periods
                    has_next = period + 1 in periods

                    if not has_previous and not has_next:
                        soft += 1

        # -------------------------------------------------
        # 3. ROOM STABILITY
        # -------------------------------------------------

        for used_rooms in course_rooms.values():

            # One room per course is ideal.
            # Every additional room adds one penalty.

            soft += max(0, len(used_rooms) - 1)

    # -----------------------------------------------------
    # FACULTY-SPECIFIC SOFT CONSTRAINTS
    # -----------------------------------------------------

    else:

        # Preserve the previous group scheduling penalties.
        for slots in faculty_group_slots.values():

            by_day = defaultdict(list)

            for slot in slots:

                day = slot // spd
                period = slot % spd

                by_day[day].append(period)

            daily_limit = math.ceil(len(slots) / days)

            for periods in by_day.values():

                # Penalize gaps between classes.
                gaps = (
                    max(periods) - min(periods) + 1
                ) - len(periods)

                soft += gaps

                # Penalize excessive classes on one day.
                excess = max(0, len(periods) - daily_limit)

                soft += excess

    return hard, soft


# ---------------------------------------------------------
# PENALTY
# ---------------------------------------------------------

def penalty(hard, soft):
    """
    Calculate the GA penalty.

    Hard violations receive a larger weight.
    """

    return HARD_WEIGHT * hard + soft


# ---------------------------------------------------------
# TOTAL PENALTY
# ---------------------------------------------------------

def total_penalty(inst, tt):
    """Return the total weighted penalty of a timetable."""

    hard, soft = evaluate(inst, tt)

    return penalty(hard, soft)
