import time

from src.data_loader import load_instance
from src.genetic_algorithm import genetic_algorithm
from src.fitness import penalty


# ITC-2007 datasets
datasets = [
    "comp01",
    "comp02",
    "comp07"
]


# GA settings
POPULATION_SIZE = 30
GENERATIONS = 50


for name in datasets:

    print("\n" + "=" * 45)
    print(f"Running GA on {name}")
    print("=" * 45)

    # Load dataset
    path = f"data/itc2007/{name}.xml"
    inst = load_instance(path)

    print(f"Courses: {len(inst['courses'])}")
    print(f"Events: {len(inst['events'])}")
    print(f"Rooms: {len(inst['rooms'])}")

    # Start timer
    start = time.perf_counter()

    # Run Genetic Algorithm
    best = genetic_algorithm(
        inst,
        population_size=POPULATION_SIZE,
        generations=GENERATIONS,
        seed=42
    )

    # End timer
    elapsed = time.perf_counter() - start

    # Display results
    print("\nResults:")
    print(f"Hard violations: {best.hard}")
    print(f"Soft violations: {best.soft}")
    print(f"Total GA penalty: {penalty(best.hard, best.soft)}")
    print(f"Execution time: {elapsed:.2f} seconds")

    if best.hard == 0:
        print("Status: Feasible timetable")
    else:
        print("Status: Infeasible timetable")