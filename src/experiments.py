"""Experiments: run every algorithm 10 times on every dataset and save the results.

Everything is saved in the results folder:
<algorithm>_<dataset>_runs.csv         one line for each run
convergence_<algorithm>_<dataset>.png  how the penalty goes down
summary.csv                            the averages, one line per algorithm and dataset
"""

import csv
import os
import platform
import statistics
import sys
import time
import tracemalloc

import matplotlib
matplotlib.use("Agg")  # save the plots as pictures, don't open windows
import matplotlib.pyplot as plt

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))  # the project folder
sys.path.insert(0, ROOT)  # so "from src.xxx import" works

from src.data_loader import load_instance
from src.hill_climbing import hill_climbing
from src.genetic_algorithm import genetic_algorithm
from src.memetic_algorithm import memetic_algorithm

TIME_LIMIT = 10  # seconds for each run
SEEDS = [1, 2, 3, 4, 5, 6, 7, 8, 9, 10]  # one run per seed
DATASETS = ["small", "medium", "large"]  # data/<name>_faculty.json (the brief needs at least 3 sizes)

# the algorithms to test
ALGORITHMS = {
    "hill_climbing": hill_climbing,
    "genetic_algorithm": genetic_algorithm,
    "memetic_algorithm": memetic_algorithm,
}

RESULTS = os.path.join(ROOT, "results")


def run_once(algorithm, inst, seed):
    """Run an algorithm one time. Returns (time in ms, memory in MB, stats)."""
    start = time.time()
    timetable, stats = algorithm(inst, time_limit=TIME_LIMIT, seed=seed)
    time_ms = (time.time() - start) * 1000

    # run it again with the same seed to measure the memory
    # (measuring memory makes the code slower, so we don't time this run)
    tracemalloc.start()
    algorithm(inst, time_limit=TIME_LIMIT, seed=seed)
    memory_mb = tracemalloc.get_traced_memory()[1] / 1024 / 1024  # [1] is the highest memory used
    tracemalloc.stop()

    return time_ms, memory_mb, stats


def save_plot(histories, name, dataset):
    """Draw the best penalty of every run and save it."""
    plt.figure(figsize=(8, 5))
    for i in range(len(histories)):
        plt.plot(histories[i], linewidth=1, label="seed " + str(SEEDS[i]))
    plt.yscale("symlog")  # like a log scale, but 0 still fits
    plt.ylim(bottom=0)  # a penalty is never below 0
    plt.xlabel("Step (hill climbing: 1000 tries, GA and MA: 1 generation)")
    plt.ylabel("Penalty")
    plt.title(name + " on the " + dataset + " dataset")
    plt.legend(fontsize=6)
    plt.savefig(os.path.join(RESULTS, "convergence_" + name + "_" + dataset + ".png"), dpi=150, bbox_inches="tight")
    plt.close()


def main():
    os.makedirs(RESULTS, exist_ok=True)
    print("Python", platform.python_version(), "on", platform.platform())
    print("Time limit:", TIME_LIMIT, "seconds per run")
    summary = []  # one line per algorithm and dataset

    for dataset in DATASETS:
        inst = load_instance(os.path.join(ROOT, "data", dataset + "_faculty.json"))

        for name in ALGORITHMS:
            algorithm = ALGORITHMS[name]
            runs = []  # one line per run, for the runs CSV
            times = []
            memories = []
            penalties = []
            clash_free_times = []  # only the runs that got to 0 hard problems
            successes = 0
            histories = []

            # run the algorithm once for every seed
            for seed in SEEDS:
                print("Running", name, "on", dataset, "with seed", seed)
                time_ms, memory_mb, stats = run_once(algorithm, inst, seed)

                clash_free = stats["clash_free_time"]  # None if it never got there
                if clash_free is not None:
                    clash_free = round(clash_free, 3)
                    clash_free_times.append(clash_free)
                success = stats["hard"] == 0  # success = no hard problems at the end
                if success:
                    successes += 1

                times.append(time_ms)
                memories.append(memory_mb)
                penalties.append(stats["penalty"])
                histories.append(stats["history"])
                runs.append([seed, round(time_ms, 1), round(memory_mb, 3), stats["penalty"],
                            stats["hard"], stats["soft"], clash_free, success])

            # save every run in a CSV file
            with open(os.path.join(RESULTS, name + "_" + dataset + "_runs.csv"), "w", newline="") as f:
                writer = csv.writer(f)
                writer.writerow(["seed", "time_ms", "memory_mb", "final_penalty",
                                "hard", "soft", "clash_free_time_s", "success"])
                writer.writerows(runs)

            save_plot(histories, name, dataset)

            # the averages over all runs
            if len(clash_free_times) > 0:
                mean_clash_free = round(statistics.mean(clash_free_times), 3)
            else:
                mean_clash_free = "never"
            line = [name, dataset,
                    round(statistics.mean(times), 1), round(statistics.stdev(times), 1),
                    round(statistics.mean(memories), 3),
                    100 * successes / len(SEEDS),
                    round(statistics.mean(penalties), 1), round(statistics.stdev(penalties), 1),
                    min(penalties), statistics.median(penalties), max(penalties),
                    mean_clash_free, len(clash_free_times)]
            summary.append(line)

            print()
            print(name, "on", dataset)
            print("  Time (ms):", line[2], "+/-", line[3])
            print("  Memory (MB):", line[4])
            print("  Success rate (%):", line[5])
            print("  Final penalty:", line[6], "+/-", line[7], "(best " + str(line[8]) + ", median " + str(line[9]) + ", worst " + str(line[10]) + ")")
            print("  Time to 0 hard problems (s):", line[11], "(in", line[12], "of", len(SEEDS), "runs)")
            print()

    # save the averages of everything in one CSV file
    with open(os.path.join(RESULTS, "summary.csv"), "w", newline="") as f:
        writer = csv.writer(f)
        writer.writerow(["algorithm", "dataset", "mean_time_ms", "std_time_ms", "mean_memory_mb",
                        "success_rate_percent", "mean_final_penalty", "std_final_penalty",
                        "best_final_penalty", "median_final_penalty", "worst_final_penalty",
                        "mean_clash_free_time_s", "runs_clash_free"])
        writer.writerows(summary)

    print("Saved everything in:", RESULTS)


if __name__ == "__main__":
    main()
