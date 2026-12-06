"""Faculty timetabling: load a dataset and score timetables.

A timetable is a list with one [slot, room] pair per class.
slot is a number from 0 to num_slots - 1, room is a position in the rooms list.
"""

import json
import random


def load_instance(path):
    """Load a dataset file and add some ready-made lists we need later."""
    with open(path) as f:
        inst = json.load(f)

    # every session of a course is one class
    inst["classes"] = []
    for course in inst["courses"]:
        for i in range(course["sessions"]):
            inst["classes"].append(course)

    inst["num_slots"] = len(inst["days"]) * inst["slots_per_day"]

    # quick lookups: group id -> size, lecturer id -> lecturer
    inst["group_size"] = {}
    for g in inst["groups"]:
        inst["group_size"][g["id"]] = g["size"]
    inst["lecturer"] = {}
    for lec in inst["lecturers"]:
        inst["lecturer"][lec["id"]] = lec

    # W is bigger than the most soft problems a timetable can have,
    # so one hard clash always costs more than all soft problems together
    inst["W"] = len(inst["classes"]) + len(inst["groups"]) * inst["num_slots"] + 1
    return inst


def random_timetable(inst):
    """Give every class a random slot and a random room."""
    timetable = []
    for c in inst["classes"]:
        slot = random.randrange(inst["num_slots"])
        room = random.randrange(len(inst["rooms"]))
        timetable.append([slot, room])
    return timetable


def penalty(timetable, inst):
    """Score a timetable. Returns (total, hard, soft). Lower is better, 0 is perfect."""
    hard = 0
    soft = 0
    busy = set()  # who is already busy in which slot
    group_slots = {}  # group id -> list of slots it has classes in

    for i in range(len(timetable)):
        slot, room = timetable[i]
        c = inst["classes"][i]
        r = inst["rooms"][room]
        lec = inst["lecturer"][c["lecturer"]]
        day = slot // inst["slots_per_day"]
        period = slot % inst["slots_per_day"]

        # HARD 1: lecturer, room or group used twice in the same slot
        things = [(slot, "lecturer", c["lecturer"]), (slot, "room", room)]
        for g in c["groups"]:
            things.append((slot, "group", g))
        for t in things:
            if t in busy:
                hard += 1
            busy.add(t)

        # HARD 2: room too small for the students
        students = 0
        for g in c["groups"]:
            students += inst["group_size"][g]
        if students > r["capacity"]:
            hard += 1

        # HARD 3: a lab must be in a lab room, a lecture in a lecture room
        if c["type"] != r["type"]:
            hard += 1

        # HARD 4: lecturer not available at this time
        if [day, period] in lec["unavailable"]:
            hard += 1

        # SOFT 1: not one of the lecturer's preferred times
        if [day, period] not in lec["preferred"]:
            soft += 1

        for g in c["groups"]:
            group_slots.setdefault(g, []).append(slot)

    # SOFT 2: empty periods between a group's classes on the same day
    for g in group_slots:
        for day in range(len(inst["days"])):
            periods = set()
            for s in group_slots[g]:
                if s // inst["slots_per_day"] == day:
                    periods.add(s % inst["slots_per_day"])
            if len(periods) > 1:
                soft += (max(periods) - min(periods) + 1) - len(periods)

    total = inst["W"] * hard + soft
    return total, hard, soft


def random_move(timetable, inst):
    """Return a copy of the timetable with one small random change."""
    new = [pair[:] for pair in timetable]  # copy, so the original stays the same
    i = random.randrange(len(new))
    move = random.randint(1, 3)
    if move == 1:  # give class i a new slot
        new[i][0] = random.randrange(inst["num_slots"])
    elif move == 2:  # give class i a new room
        new[i][1] = random.randrange(len(inst["rooms"]))
    else:  # swap the slots of class i and class j
        j = random.randrange(len(new))
        new[i][0], new[j][0] = new[j][0], new[i][0]
    return new


def room_utilization(timetable, inst):
    """Average % of seats filled in the rooms used (for reporting only)."""
    total = 0
    for i in range(len(timetable)):
        c = inst["classes"][i]
        students = 0
        for g in c["groups"]:
            students += inst["group_size"][g]
        total += students / inst["rooms"][timetable[i][1]]["capacity"]
    return 100 * total / len(timetable)
