import json
import os
import random
import sys
import xml.etree.ElementTree as ET


# ---------------------------------------------------------
# NORMALIZE
# ---------------------------------------------------------

def normalize(raw):
    """Validate a raw instance and build the derived events list."""

    inst = dict(raw)

    # Check required keys
    for key in ("days", "slots_per_day", "rooms", "courses"):
        if key not in inst:
            raise ValueError(f"Instance is missing '{key}'")

    # Convert day names into the number of days
    if isinstance(inst["days"], list):
        inst["day_names"] = inst["days"]
        inst["days"] = len(inst["days"])

    # Validate dimensions
    if not isinstance(inst["days"], int) or not isinstance(inst["slots_per_day"], int):
        raise ValueError("Days and slots_per_day must be integers.")

    if inst["days"] <= 0 or inst["slots_per_day"] <= 0:
        raise ValueError("Days and slots_per_day must be greater than zero.")

    # Validate rooms and courses
    if not inst["rooms"]:
        raise ValueError("The instance must contain at least one room.")

    if not inst["courses"]:
        raise ValueError("The instance must contain at least one course.")

    inst.setdefault("name", "unnamed")

    inst["n_slots"] = inst["days"] * inst["slots_per_day"]

    # Add min_days for compatibility with faculty datasets
    for course in inst["courses"]:
        course.setdefault("min_days", 0)

    # Convert availability lists into sets
    teacher_unavailable = {
        teacher: set(slots)
        for teacher, slots in inst.get("teacher_unavailable", {}).items()
    }

    course_unavailable = {
        course: set(slots)
        for course, slots in inst.get("course_unavailable", {}).items()
    }

    course_rooms = inst.get("course_rooms", {})

    teacher_preferred = {
        teacher: set(slots)
        for teacher, slots in inst.get("teacher_preferred", {}).items()
    }

    capacity_soft = inst.get("capacity_soft", False)

    # Build events
    events = []

    for course in inst["courses"]:

        teacher = course["teacher"]
        course_id = course["id"]

        unavailable = frozenset(
            teacher_unavailable.get(teacher, set())
            | course_unavailable.get(course_id, set())
        )

        preferred = (
            frozenset(teacher_preferred[teacher])
            if teacher in teacher_preferred
            else None
        )

        # Find allowed rooms
        if course_id in course_rooms:

            allowed_rooms = [
                i for i, room in enumerate(inst["rooms"])
                if room["id"] in course_rooms[course_id]
            ]

        elif capacity_soft:

            # ITC-2007 capacity is a soft constraint.
            # Keep all rooms so fitness can count capacity violations.
            allowed_rooms = list(range(len(inst["rooms"])))

        else:

            # Faculty capacity is a hard constraint.
            allowed_rooms = [
                i for i, room in enumerate(inst["rooms"])
                if room["capacity"] >= course["students"]
            ]

        # If no room is available, keep all rooms.
        # Fitness can count capacity violations.
        if not allowed_rooms:
            allowed_rooms = list(range(len(inst["rooms"])))

        # Create one event for each course session
        for session in range(course["sessions"]):

            events.append({
                "id": len(events),
                "course": course_id,
                "session": session,
                "teacher": teacher,
                "groups": list(course["groups"]),
                "students": course["students"],
                "unavail": unavailable,
                "preferred": preferred,
                "rooms_ok": allowed_rooms
            })

    inst["events"] = events

    return inst


# ---------------------------------------------------------
# SLOT CONVERSION
# ---------------------------------------------------------

def slot_to_day_time(inst, slot):
    """Convert a slot number into day and time indices."""

    day = slot // inst["slots_per_day"]
    time = slot % inst["slots_per_day"]

    return day, time


# ---------------------------------------------------------
# ITC-2007 CTT PARSER
# ---------------------------------------------------------

_SECTIONS = {
    "COURSES:",
    "ROOMS:",
    "CURRICULA:",
    "UNAVAILABILITY_CONSTRAINTS:"
}


def parse_itc2007(path):
    """
    Parse a standard text-format ITC-2007 Track-3 CTT file.

    Supports:
    COURSES
    ROOMS
    CURRICULA
    UNAVAILABILITY_CONSTRAINTS
    """

    header = {}
    sections = {}
    current_section = None

    with open(path, encoding="utf-8") as file:

        for line in file:

            line = line.strip()

            if not line:
                continue

            upper_line = line.upper()

            if upper_line in _SECTIONS:

                current_section = upper_line
                sections[current_section] = []

            elif upper_line.startswith("END"):
                break

            elif current_section is None and ":" in line:

                key, value = line.split(":", 1)
                header[key.strip()] = value.strip()

            elif current_section is not None:

                sections[current_section].append(line.split())

    # Read dimensions
    days = int(header["Days"])
    slots_per_day = int(header["Periods_per_day"])

    # Map courses to student groups (curricula)
    groups_of = {}

    for tokens in sections.get("CURRICULA:", []):

        for course_id in tokens[2:]:

            groups_of.setdefault(course_id, []).append(tokens[0])

    # Read courses
    courses = []

    for tokens in sections.get("COURSES:", []):

        course_id = tokens[0]
        teacher = tokens[1]
        lectures = int(tokens[2])
        min_days = int(tokens[3])
        students = int(tokens[4])

        courses.append({
            "id": course_id,
            "teacher": teacher,
            "groups": groups_of.get(course_id, []),
            "students": students,
            "sessions": lectures,
            "min_days": min_days
        })

    # Read rooms
    rooms = [
        {
            "id": tokens[0],
            "capacity": int(tokens[1])
        }
        for tokens in sections.get("ROOMS:", [])
    ]

    # Read unavailable periods
    course_unavailable = {}

    for course_id, day, period in sections.get(
        "UNAVAILABILITY_CONSTRAINTS:", []
    ):

        slot = int(day) * slots_per_day + int(period)

        course_unavailable.setdefault(course_id, []).append(slot)

    return {
        "name": header.get("Name", os.path.basename(path)),
        "days": days,
        "slots_per_day": slots_per_day,
        "rooms": rooms,
        "courses": courses,
        "course_unavailable": course_unavailable,
        "capacity_soft": True
    }


# ---------------------------------------------------------
# ITC-2007 XML PARSER
# ---------------------------------------------------------

def parse_itc2007_xml(path):
    """
    Parse an ITC-2007 instance in XML format.

    Supports:
    - Course information
    - Curricula
    - Room information
    - Period constraints
    - Room constraints
    - Minimum working days
    """

    root = ET.parse(path).getroot()

    descriptor = root.find("descriptor")

    if descriptor is None:
        raise ValueError("XML instance is missing its descriptor.")

    days_element = descriptor.find("days")
    periods_element = descriptor.find("periods_per_day")

    if days_element is None or periods_element is None:
        raise ValueError("XML descriptor is missing scheduling dimensions.")

    days = int(days_element.get("value"))
    slots_per_day = int(periods_element.get("value"))

    # Map courses to curricula
    groups_of = {}

    curricula = root.find("curricula")

    if curricula is not None:

        for curriculum in curricula:

            for course in curriculum.findall("course"):

                course_id = course.get("ref")

                groups_of.setdefault(course_id, []).append(
                    curriculum.get("id")
                )

    # Read courses
    courses = []

    courses_element = root.find("courses")

    if courses_element is None:
        raise ValueError("XML instance is missing its courses section.")

    for course in courses_element:

        courses.append({
            "id": course.get("id"),
            "teacher": course.get("teacher"),
            "groups": groups_of.get(course.get("id"), []),
            "students": int(course.get("students")),
            "sessions": int(course.get("lectures")),
            "min_days": int(course.get("min_days", 0))
        })

    # Read rooms
    rooms = []

    rooms_element = root.find("rooms")

    if rooms_element is None:
        raise ValueError("XML instance is missing its rooms section.")

    for room in rooms_element:

        rooms.append({
            "id": room.get("id"),
            "capacity": int(room.get("size"))
        })

    course_unavailable = {}
    course_rooms = {}

    constraints = root.find("constraints")

    if constraints is not None:

        for constraint in constraints:

            course_id = constraint.get("course")
            constraint_type = constraint.get("type", "").lower()

            # Period constraints
            if constraint_type == "period":

                for timeslot in constraint.findall("timeslot"):

                    slot = (
                        int(timeslot.get("day")) * slots_per_day
                        + int(timeslot.get("period"))
                    )

                    course_unavailable.setdefault(
                        course_id, []
                    ).append(slot)

            # Room constraints
            elif constraint_type == "room":

                course_rooms.setdefault(
                    course_id, []
                ).extend(
                    room.get("ref")
                    for room in constraint.findall("room")
                )

    return {
        "name": root.get("name", os.path.basename(path)),
        "days": days,
        "slots_per_day": slots_per_day,
        "rooms": rooms,
        "courses": courses,
        "course_unavailable": course_unavailable,
        "course_rooms": course_rooms,
        "capacity_soft": True
    }


# ---------------------------------------------------------
# LOAD INSTANCE
# ---------------------------------------------------------

def load_instance(path):
    """
    Load an instance and detect its actual file format.

    XML content is detected even if the file extension is .ctt.
    Standard text CTT and JSON files are also supported.
    """

    with open(path, encoding="utf-8") as file:
        first_content = file.read(512).lstrip()

    # Detect XML by its actual content, not just its extension
    if first_content.startswith("<?xml") or first_content.startswith("<instance"):

        raw = parse_itc2007_xml(path)

    elif path.lower().endswith((".ctt", ".txt")):

        raw = parse_itc2007(path)

    else:

        with open(path, encoding="utf-8") as file:
            raw = json.load(file)

    return normalize(raw)


# ---------------------------------------------------------
# SAVE RAW DATA
# ---------------------------------------------------------

def save_raw(raw, path):

    with open(path, "w", encoding="utf-8") as file:

        json.dump(raw, file, indent=4)


# ---------------------------------------------------------
# FACULTY DATASET GENERATOR
# ---------------------------------------------------------

def generate_faculty_dataset(
    name,
    n_groups,
    courses_per_group,
    n_teachers,
    n_rooms,
    days=5,
    slots_per_day=8,
    seed=0
):
    """
    Generate a faculty dataset for small, medium and large tests.
    """

    rng = random.Random(seed)

    n_slots = days * slots_per_day

    # Generate rooms
    rooms = [
        {
            "id": f"R{i + 1}",
            "capacity": rng.choice([30, 40, 60, 100])
        }
        for i in range(n_rooms)
    ]

    rooms[0]["capacity"] = 100

    # Generate teachers
    teachers = [
        f"T{i + 1}"
        for i in range(n_teachers)
    ]

    # Generate courses
    courses = []
    k = 0

    for group in range(n_groups):

        for course_number in range(courses_per_group):

            courses.append({
                "id": f"C{group + 1}_{course_number + 1}",
                "teacher": teachers[k % n_teachers],
                "groups": [f"G{group + 1}"],
                "students": rng.choice([20, 25, 30, 35, 40]),
                "sessions": rng.choice([1, 2, 2, 3])
            })

            k += 1

    # Generate teacher availability and preferences
    unavailable = {}
    preferred = {}

    for teacher in teachers:

        unavailable[teacher] = sorted(
            rng.sample(range(n_slots), 3)
        )

        good_days = rng.sample(range(days), 3)

        preferred[teacher] = [
            slot
            for slot in range(n_slots)
            if slot // slots_per_day in good_days
        ]

    return {
        "name": name,
        "days": days,
        "slots_per_day": slots_per_day,
        "rooms": rooms,
        "courses": courses,
        "teacher_unavailable": unavailable,
        "teacher_preferred": preferred,
        "capacity_soft": False
    }


# ---------------------------------------------------------
# GENERATE ALL DATASETS
# ---------------------------------------------------------

def generate_all(folder="data"):

    os.makedirs(folder, exist_ok=True)

    specs = [
        ("small_faculty", 4, 5, 8, 6, 6, 1),
        ("medium_faculty", 8, 6, 20, 10, 8, 2),
        ("large_faculty", 16, 7, 40, 14, 8, 3)
    ]

    for name, groups, courses_per_group, teachers, rooms, slots_per_day, seed in specs:

        raw = generate_faculty_dataset(
            name,
            groups,
            courses_per_group,
            teachers,
            rooms,
            slots_per_day=slots_per_day,
            seed=seed
        )

        save_raw(
            raw,
            os.path.join(folder, name + ".json")
        )

        inst = normalize(raw)

        print(
            f"{name}: "
            f"{len(raw['courses'])} courses -> "
            f"{len(inst['events'])} classes, "
            f"{rooms} rooms, "
            f"{inst['n_slots']} slots"
        )


# ---------------------------------------------------------
# MAIN
# ---------------------------------------------------------

if __name__ == "__main__":

    generate_all(
        sys.argv[1] if len(sys.argv) > 1 else "data"
    )
