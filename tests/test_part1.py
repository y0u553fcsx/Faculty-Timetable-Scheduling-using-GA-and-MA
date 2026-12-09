import os
import random
import tempfile

from src.data_loader import load_instance, generate_all
from src.fitness import evaluate, penalty

from src.genetic_algorithm import (
    generate_initial_population,
    mutate,
    Individual,
    tournament_selection,
    uniform_crossover,
    select_elites,
    genetic_algorithm
)


# ---------------------------------------------------------
# LOAD DATASETS
# ---------------------------------------------------------

# Generate faculty datasets if they do not exist.
if not os.path.exists("data/small_faculty.json"):
    generate_all("data")


SMALL = load_instance("data/small_faculty.json")
MEDIUM = load_instance("data/medium_faculty.json")
LARGE = load_instance("data/large_faculty.json")


# ---------------------------------------------------------
# 1. FACULTY DATASET EVENT COUNTS
# ---------------------------------------------------------

def test_event_count():

    for inst in (SMALL, MEDIUM, LARGE):

        assert len(inst["events"]) == sum(
            c["sessions"] for c in inst["courses"]
        )


# ---------------------------------------------------------
# 2. STANDARD ITC CTT PARSER
# ---------------------------------------------------------

def test_itc_parser():

    text = """Name: Toy
Courses: 2
Rooms: 2
Days: 5
Periods_per_day: 4
Curricula: 1
Constraints: 1

COURSES:
c1 t1 3 2 20 0
c2 t2 2 1 30 0

ROOMS:
A 32 1
B 20 1

CURRICULA:
q1 2 c1 c2

UNAVAILABILITY_CONSTRAINTS:
c1 3 2

END.
"""

    with tempfile.NamedTemporaryFile(
        "w",
        suffix=".ctt",
        delete=False
    ) as f:

        f.write(text)
        path = f.name

    try:
        inst = load_instance(path)

    finally:
        os.unlink(path)

    assert len(inst["events"]) == 5
    assert inst["n_slots"] == 20
    assert len(inst["rooms"]) == 2
    assert inst["capacity_soft"] is True

    assert inst["events"][0]["groups"] == ["q1"]

    assert 3 * 4 + 2 in inst["events"][0]["unavail"]


# ---------------------------------------------------------
# 3. ITC XML DATASETS
# ---------------------------------------------------------

def test_itc_xml_datasets():

    expected = {
        "comp01.xml": 160,
        "comp02.xml": 283,
        "comp07.xml": 434
    }

    for filename, expected_events in expected.items():

        path = os.path.join("data", "itc2007", filename)

        assert os.path.exists(path), f"{filename} not found"

        inst = load_instance(path)

        assert len(inst["events"]) == expected_events
        assert len(inst["rooms"]) > 0
        assert inst["n_slots"] > 0
        assert inst["capacity_soft"] is True


# ---------------------------------------------------------
# 4. ITC COMP01 DETAILS
# ---------------------------------------------------------

def test_itc_xml_comp01_details():

    inst = load_instance("data/itc2007/comp01.xml")

    assert len(inst["courses"]) == 30
    assert len(inst["rooms"]) == 6
    assert len(inst["events"]) == 160
    assert inst["n_slots"] == 30

    c2 = [
        e for e in inst["events"]
        if e["course"] == "c0002"
    ]

    assert c2, "Course c0002 was not found"

    assert all(
        inst["rooms"][r]["id"] == "rC"
        for e in c2
        for r in e["rooms_ok"]
    )


# ---------------------------------------------------------
# 5. INITIAL POPULATION
# ---------------------------------------------------------

def test_population_valid():

    rng = random.Random(1)

    pop = generate_initial_population(
        MEDIUM,
        20,
        rng=rng
    )

    assert len(pop) == 20

    for tt in pop:

        assert len(tt) == len(MEDIUM["events"])

        for ev, (s, r) in zip(MEDIUM["events"], tt):

            assert 0 <= s < MEDIUM["n_slots"]
            assert r in ev["rooms_ok"]

        evaluate(MEDIUM, tt)


# ---------------------------------------------------------
# 6. MUTATION
# ---------------------------------------------------------

def test_mutation_changes_and_preserves():

    rng = random.Random(2)

    tt = generate_initial_population(
        MEDIUM,
        1,
        rng=rng
    )[0]

    for _ in range(200):

        original = list(tt)

        mutated = mutate(MEDIUM, tt, rng)

        assert tt == original
        assert mutated != tt
        assert len(mutated) == len(tt)

        for ev, (s, r) in zip(MEDIUM["events"], mutated):

            assert 0 <= s < MEDIUM["n_slots"]
            assert r in ev["rooms_ok"]


# ---------------------------------------------------------
# 7. FITNESS EVALUATION
# ---------------------------------------------------------

def test_fitness_evaluation():

    tt = generate_initial_population(
        SMALL,
        1,
        rng=random.Random(3)
    )[0]

    hard, soft = evaluate(SMALL, tt)

    assert isinstance(hard, int)
    assert isinstance(soft, int)

    assert hard >= 0
    assert soft >= 0

    assert penalty(hard, soft) >= 0


# ---------------------------------------------------------
# 8. TOURNAMENT SELECTION
# ---------------------------------------------------------

def test_tournament_selection():

    rng = random.Random(4)

    population = []

    for tt in generate_initial_population(
        SMALL,
        10,
        rng=rng
    ):

        hard, soft = evaluate(SMALL, tt)

        population.append(
            Individual(tt, hard, soft)
        )

    selected = tournament_selection(
        population,
        3,
        rng
    )

    assert selected in population


# ---------------------------------------------------------
# 9. UNIFORM CROSSOVER
# ---------------------------------------------------------

def test_uniform_crossover():

    rng = random.Random(5)

    parent1 = generate_initial_population(
        SMALL,
        1,
        rng=rng
    )[0]

    parent2 = generate_initial_population(
        SMALL,
        1,
        rng=rng
    )[0]

    child = uniform_crossover(
        parent1,
        parent2,
        rng
    )

    assert len(child) == len(parent1)

    for i, gene in enumerate(child):

        assert gene[0] in (
            parent1[i][0],
            parent2[i][0]
        )

        assert gene[1] in (
            parent1[i][1],
            parent2[i][1]
        )


# ---------------------------------------------------------
# 10. ELITISM
# ---------------------------------------------------------

def test_select_elites():

    rng = random.Random(6)

    population = []

    for tt in generate_initial_population(
        SMALL,
        10,
        rng=rng
    ):

        hard, soft = evaluate(SMALL, tt)

        population.append(
            Individual(tt, hard, soft)
        )

    elites = select_elites(population, 2)

    assert len(elites) == 2

    assert elites[0].penalty <= elites[1].penalty


# ---------------------------------------------------------
# 11. COMPLETE GENETIC ALGORITHM
# ---------------------------------------------------------

def test_genetic_algorithm():

    tt, stats = genetic_algorithm(
        SMALL,
        time_limit=1,
        seed=42,
        population_size=10
    )

    assert len(tt) == len(SMALL["events"])

    assert stats["hard"] >= 0
    assert stats["soft"] >= 0

    # the stats must match the returned timetable
    assert evaluate(SMALL, tt) == (stats["hard"], stats["soft"])

    assert stats["penalty"] == penalty(
        stats["hard"],
        stats["soft"]
    )


# ---------------------------------------------------------
# HELPER FOR ITC FITNESS TESTS
# ---------------------------------------------------------

def create_itc_test_instance(courses, events, rooms):

    return {
        "days": 5,
        "slots_per_day": 4,
        "n_slots": 20,
        "capacity_soft": True,
        "courses": courses,
        "events": events,
        "rooms": rooms
    }


def make_event(
    course,
    teacher,
    groups,
    rooms_ok=None,
    unavail=None
):

    return {
        "course": course,
        "teacher": teacher,
        "groups": groups,
        "students": 20,
        "unavail": set() if unavail is None else set(unavail),
        "preferred": None,
        "rooms_ok": [0, 1] if rooms_ok is None else rooms_ok
    }


# ---------------------------------------------------------
# 12. ITC ROOM CAPACITY
# ---------------------------------------------------------

def test_itc_room_capacity():

    inst = create_itc_test_instance(
        courses=[
            {"id": "c1", "min_days": 0}
        ],
        events=[
            {
                "course": "c1",
                "teacher": "t1",
                "groups": [],
                "students": 25,
                "unavail": set(),
                "preferred": None,
                "rooms_ok": [0]
            }
        ],
        rooms=[
            {"id": "r1", "capacity": 20}
        ]
    )

    hard, soft = evaluate(inst, [(0, 0)])

    assert hard == 0
    assert soft == 5


# ---------------------------------------------------------
# 13. ITC MINIMUM WORKING DAYS
# ---------------------------------------------------------

def test_itc_minimum_working_days():

    inst = create_itc_test_instance(
        courses=[
            {"id": "c1", "min_days": 3}
        ],
        events=[
            make_event("c1", "t1", []),
            make_event("c1", "t1", []),
            make_event("c1", "t1", [])
        ],
        rooms=[
            {"id": "r1", "capacity": 30},
            {"id": "r2", "capacity": 30}
        ]
    )

    tt = [
        (0, 0),
        (1, 0),
        (4, 0)
    ]

    hard, soft = evaluate(inst, tt)

    assert hard == 0
    assert soft == 1


# ---------------------------------------------------------
# 14. ITC CURRICULUM COMPACTNESS
# ---------------------------------------------------------

def test_itc_curriculum_compactness():

    inst = create_itc_test_instance(
        courses=[
            {"id": "c1", "min_days": 0},
            {"id": "c2", "min_days": 0},
            {"id": "c3", "min_days": 0}
        ],
        events=[
            make_event("c1", "t1", ["q1"]),
            make_event("c2", "t2", ["q1"]),
            make_event("c3", "t3", ["q1"])
        ],
        rooms=[
            {"id": "r1", "capacity": 30}
        ]
    )

    tt = [
        (0, 0),
        (2, 0),
        (4, 0)
    ]

    hard, soft = evaluate(inst, tt)

    assert hard == 0
    assert soft == 3


# ---------------------------------------------------------
# 15. ITC ROOM STABILITY
# ---------------------------------------------------------

def test_itc_room_stability():

    inst = create_itc_test_instance(
        courses=[
            {"id": "c1", "min_days": 0}
        ],
        events=[
            make_event("c1", "t1", [], rooms_ok=[0, 1]),
            make_event("c1", "t1", [], rooms_ok=[0, 1])
        ],
        rooms=[
            {"id": "r1", "capacity": 30},
            {"id": "r2", "capacity": 30}
        ]
    )

    tt = [
        (0, 0),
        (1, 1)
    ]

    hard, soft = evaluate(inst, tt)

    assert hard == 0
    assert soft == 1


# ---------------------------------------------------------
# 16. ITC ROOM OCCUPANCY
# ---------------------------------------------------------

def test_itc_room_occupancy():

    inst = create_itc_test_instance(
        courses=[
            {"id": "c1", "min_days": 0},
            {"id": "c2", "min_days": 0}
        ],
        events=[
            make_event("c1", "t1", []),
            make_event("c2", "t2", [])
        ],
        rooms=[
            {"id": "r1", "capacity": 50},
            {"id": "r2", "capacity": 50}
        ]
    )

    hard, soft = evaluate(inst, [(0, 0), (0, 0)])

    assert hard == 1


# ---------------------------------------------------------
# 17. ITC TEACHER CONFLICT
# ---------------------------------------------------------

def test_itc_teacher_conflict():

    inst = create_itc_test_instance(
        courses=[
            {"id": "c1", "min_days": 0},
            {"id": "c2", "min_days": 0}
        ],
        events=[
            make_event("c1", "t1", []),
            make_event("c2", "t1", [])
        ],
        rooms=[
            {"id": "r1", "capacity": 50},
            {"id": "r2", "capacity": 50}
        ]
    )

    hard, soft = evaluate(inst, [(0, 0), (0, 1)])

    assert hard == 1


# ---------------------------------------------------------
# 18. ITC CURRICULUM CONFLICT
# ---------------------------------------------------------

def test_itc_curriculum_conflict():

    inst = create_itc_test_instance(
        courses=[
            {"id": "c1", "min_days": 0},
            {"id": "c2", "min_days": 0}
        ],
        events=[
            make_event("c1", "t1", ["q1"]),
            make_event("c2", "t2", ["q1"])
        ],
        rooms=[
            {"id": "r1", "capacity": 50},
            {"id": "r2", "capacity": 50}
        ]
    )

    hard, soft = evaluate(inst, [(0, 0), (0, 1)])

    assert hard == 1


# ---------------------------------------------------------
# 19. ITC UNAVAILABILITY
# ---------------------------------------------------------

def test_itc_unavailability():

    inst = create_itc_test_instance(
        courses=[
            {"id": "c1", "min_days": 0}
        ],
        events=[
            make_event("c1", "t1", [], unavail={3})
        ],
        rooms=[
            {"id": "r1", "capacity": 50},
            {"id": "r2", "capacity": 50}
        ]
    )

    hard, soft = evaluate(inst, [(3, 0)])

    assert hard == 1


# ---------------------------------------------------------
# 20. ITC ROOM RESTRICTION
# ---------------------------------------------------------

def test_itc_room_restriction():

    inst = create_itc_test_instance(
        courses=[
            {"id": "c1", "min_days": 0}
        ],
        events=[
            make_event("c1", "t1", [], rooms_ok=[0])
        ],
        rooms=[
            {"id": "r1", "capacity": 50},
            {"id": "r2", "capacity": 50}
        ]
    )

    hard, soft = evaluate(inst, [(0, 1)])

    assert hard == 1