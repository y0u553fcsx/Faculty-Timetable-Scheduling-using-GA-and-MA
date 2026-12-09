import csv
import os
import platform
import statistics
import sys
import time
import tracemalloc

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

from timetable import load_instance
from hill_climbing import hill_climbing
# from genetic_algorithm import genetic_algorithm
# from memetic_algorithm import memetic_algorithm


SRC_FOLDER = os.path.dirname(os.path.abspath(__file__))
ROOT_FOLDER = os.path.dirname(SRC_FOLDER)
RESULTS_FOLDER = os.path.join(ROOT_FOLDER, "results")

DATASETS = {
    "small": os.path.join(ROOT_FOLDER, "data", "small_faculty.json"),
    "medium": os.path.join(ROOT_FOLDER, "data", "medium_faculty.json"),
}
SEEDS = [1, 2, 3, 4, 5, 6, 7, 8, 9, 10]
TIME_LIMIT = 10
TRIES_PER_POINT = 1000

os.makedirs(RESULTS_FOLDER, exist_ok=True)


def run_hill_climbing(inst, seed):
    return hill_climbing(inst, time_limit=TIME_LIMIT, seed=seed)


# def run_ga(inst, seed):
#     return genetic_algorithm(inst, time_limit=TIME_LIMIT, seed=seed)


# def run_ma(inst, seed):
#     return memetic_algorithm(inst, time_limit=TIME_LIMIT, seed=seed)


ALGORITHMS = {
    "hill_climbing": run_hill_climbing,
    # "genetic_algorithm": run_ga,
    # "memetic_algorithm": run_ma,
}


def run_one_experiment(run_function, inst, seed):
    start = time.perf_counter()
    timetable, stats = run_function(inst, seed)
    time_ms = (time.perf_counter() - start) * 1000

    tracemalloc.start()
    run_function(inst, seed)
    current, peak = tracemalloc.get_traced_memory()
    tracemalloc.stop()

    return {
        "seed": seed,
        "time_ms": time_ms,
        "memory_mb": peak / 1024 / 1024,
        "final_penalty": stats["penalty"],
        "hard": stats["hard"],
        "soft": stats["soft"],
        "clash_free_time": stats["clash_free_time"],
        "success": stats["hard"] == 0,
        "history": stats["history"],
    }


def average(numbers):
    if len(numbers) == 0:
        return None
    return statistics.mean(numbers)


def spread(numbers):
    if len(numbers) < 2:
        return 0.0
    return statistics.stdev(numbers)


def round_or_none(value, digits):
    if value is None:
        return None
    return round(value, digits)


def save_runs(results, algo_name, dataset_name):
    filename = os.path.join(RESULTS_FOLDER, algo_name + "_" + dataset_name + "_runs.csv")
    with open(filename, "w", newline="") as file:
        writer = csv.writer(file)
        writer.writerow(["seed", "time_ms", "memory_mb", "final_penalty", "hard", "soft", "clash_free_time_s", "success"])
        for r in results:
            writer.writerow([
                r["seed"],
                round(r["time_ms"], 1),
                round(r["memory_mb"], 3),
                r["final_penalty"],
                r["hard"],
                r["soft"],
                round_or_none(r["clash_free_time"], 4),
                r["success"],
            ])


def plot_convergence(results, inst, algo_name, dataset_name):
    plt.figure(figsize=(8, 5))
    for r in results:
        history = r["history"]
        tries = [i * TRIES_PER_POINT for i in range(len(history))]
        plt.plot(tries, history, alpha=0.6, linewidth=1, label="seed " + str(r["seed"]))
    plt.axhline(inst["W"], color="red", linestyle="--", label="clash-free line (penalty = W)")
    plt.yscale("symlog", linthresh=1)
    plt.ylim(bottom=0)
    plt.xlabel("Number of tries")
    plt.ylabel("Penalty")
    plt.title(algo_name + " convergence on the " + dataset_name + " dataset (" + str(len(results)) + " runs)")
    plt.legend(fontsize=6, ncol=2)
    plt.tight_layout()
    plt.savefig(os.path.join(RESULTS_FOLDER, "convergence_" + algo_name + "_" + dataset_name + ".png"), dpi=150)
    plt.close()


def summarize(results, algo_name, dataset_name):
    times = [r["time_ms"] for r in results]
    memories = [r["memory_mb"] for r in results]
    penalties = [r["final_penalty"] for r in results]
    clash_free_times = [r["clash_free_time"] for r in results if r["clash_free_time"] is not None]
    successes = [r for r in results if r["success"]]

    return {
        "algorithm": algo_name,
        "dataset": dataset_name,
        "mean_time_ms": average(times),
        "std_time_ms": spread(times),
        "mean_memory_mb": average(memories),
        "success_rate_percent": 100 * len(successes) / len(results),
        "mean_final_penalty": average(penalties),
        "std_final_penalty": spread(penalties),
        "best_final_penalty": min(penalties),
        "mean_clash_free_time_s": average(clash_free_times),
        "runs_clash_free": len(clash_free_times),
    }


def print_summary(s, runs):
    print(s["algorithm"], "on", s["dataset"], "(" + str(runs) + " runs)")
    print("  Time (ms):", round(s["mean_time_ms"], 1), "+/-", round(s["std_time_ms"], 1))
    print("  Memory (MB):", round(s["mean_memory_mb"], 3))
    print("  Final penalty:", round(s["mean_final_penalty"], 1), "+/-", round(s["std_final_penalty"], 1),
          "(best", str(s["best_final_penalty"]) + ")")
    if s["mean_clash_free_time_s"] is None:
        print("  Clash-free time (s): never reached")
    else:
        print("  Clash-free time (s):", round(s["mean_clash_free_time_s"], 3),
              "(reached in", s["runs_clash_free"], "of", runs, "runs)")
    print("  Success rate (%):", s["success_rate_percent"])
    print()


def save_summary(summaries):
    filename = os.path.join(RESULTS_FOLDER, "summary.csv")
    with open(filename, "w", newline="") as file:
        writer = csv.writer(file)
        writer.writerow(list(summaries[0].keys()))
        for s in summaries:
            writer.writerow([round_or_none(v, 4) if isinstance(v, float) else v for v in s.values()])


def print_environment():
    print("Python:", sys.version.split()[0])
    print("OS:", platform.platform())
    print("CPU:", platform.processor())
    print("matplotlib:", matplotlib.__version__)
    print("Time limit per run:", TIME_LIMIT, "seconds")
    print()


def main():
    print_environment()
    summaries = []

    for dataset_name, path in DATASETS.items():
        inst = load_instance(path)

        for algo_name, run_function in ALGORITHMS.items():
            results = []
            for seed in SEEDS:
                print("running", algo_name, dataset_name, "seed", seed)
                results.append(run_one_experiment(run_function, inst, seed))

            save_runs(results, algo_name, dataset_name)
            plot_convergence(results, inst, algo_name, dataset_name)
            summary = summarize(results, algo_name, dataset_name)
            summaries.append(summary)
            print()
            print_summary(summary, len(results))

    save_summary(summaries)
    print("Saved CSV files and plots in:", RESULTS_FOLDER)


main()
