from src.data_loader import load_instance
from src.genetic_algorithm import genetic_algorithm


# ITC-2007 datasets
datasets = [
    "comp01",
    "comp02",
    "comp07"
]


# GA settings
POPULATION_SIZE = 30
TIME_LIMIT = 30  # seconds for each dataset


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

    # Run Genetic Algorithm
    tt, stats = genetic_algorithm(
        inst,
        time_limit=TIME_LIMIT,
        seed=42,
        population_size=POPULATION_SIZE
    )

    # Display results
    print("\nResults:")
    print(f"Hard violations: {stats['hard']}")
    print(f"Soft violations: {stats['soft']}")
    print(f"Total GA penalty: {stats['penalty']}")
    print(f"Generations: {stats['generations']}")
    print(f"Execution time: {stats['time']:.2f} seconds")

    if stats["hard"] == 0:
        print("Status: Feasible timetable")
    else:
        print("Status: Infeasible timetable")