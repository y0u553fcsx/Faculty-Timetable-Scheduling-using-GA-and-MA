import os
import random
import tempfile

from src.data_loader import load_instance, generate_all
from src.fitness import evaluate, penalty

from genetic_algorithm import (
    generate_initial_population,
    mutate,
    Individual,
    tournament_selection,
    uniform_crossover,
    select_elites,
    genetic_algorithm
)

if not os.path.exists("data/small_faculty.json"):
    generate_all("data")

SMALL = load_instance("data/small_faculty.json")
MEDIUM = load_instance("data/medium_faculty.json")

def test_event_count():
    for inst in (SMALL, MEDIUM):
        assert len(inst["events"]) == sum(
            c["sessions"] for c in inst["courses"]
        )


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
        "w", suffix=".ctt", delete=False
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
    assert inst["events"][0]["sessions"] == 0

    assert 3 * 4 + 2 in inst["events"][0]["unavail"]


def test_itc_xml_official_comp01():

    path = "data/ITC-2007/comp01.xml"

    assert os.path.exists(path), "comp01.xml dataset not found"

    inst = load_instance(path)

    assert len(inst["courses"]) == 30
    assert len(inst["rooms"]) == 6
    assert len(inst["events"]) == 160
    assert inst["n_slots"] == 30
    assert inst["capacity_soft"] is True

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


def test_population_valid():

    rng = random.Random(1)

    pop = generate_initial_population(
        MEDIUM, 20, rng=rng
    )

    assert len(pop) == 20

    for tt in pop:

        assert len(tt) == len(MEDIUM["events"])

        for ev, (s, r) in zip(MEDIUM["events"], tt):

            assert 0 <= s < MEDIUM["n_slots"]
            assert r in ev["rooms_ok"]

        evaluate(MEDIUM, tt)


def test_mutation_changes_and_preserves():

    rng = random.Random(2)

    tt = generate_initial_population(
        MEDIUM, 1, rng=rng
    )[0]

    for _ in range(200):

        orig = list(tt)

        m = mutate(MEDIUM, tt, rng)

        assert tt == orig, "Input timetable must not be modified"
        assert m != tt, "Mutation must change the timetable"
        assert len(m) == len(tt)

        for ev, (s, r) in zip(MEDIUM["events"], m):

            assert 0 <= s < MEDIUM["n_slots"]
            assert r in ev["rooms_ok"]