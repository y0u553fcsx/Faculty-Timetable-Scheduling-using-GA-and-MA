"""Batch experiments: run every method on every instance several times.

All methods get the same instances and the same time limit (Phase I, 7.2).

Output: results/results.csv with one row per run and these columns:
    method, instance, run, seed, time_limit_s,
    penalty, hard_clashes, soft_problems, clash_free,
    time_s, time_to_clash_free_s, memory_mb, room_utilization_pct

Then summary statistics per (method, instance): mean, median, std, best, worst,
and comparison plots saved to results/.
"""

METHODS = ["GA", "MA", "HC"]
RUNS_PER_EXPERIMENT = 10
TIME_LIMIT_S = 60


def run_once(method, instance, seed, time_limit):
    """Run one method once and return a dict with the columns above.

    Memory can be measured with tracemalloc. TODO: implement.
    """
    raise NotImplementedError


def run_all(instance_paths):
    """Run every method on every instance RUNS_PER_EXPERIMENT times. TODO."""
    raise NotImplementedError


def summarise(csv_path):
    """Compute mean, median, std, best and worst per method and instance. TODO."""
    raise NotImplementedError


def plot_results(csv_path):
    """Plot time, memory, penalty and scalability with all methods on the same axes. TODO."""
    raise NotImplementedError


if __name__ == "__main__":
    run_all(["data/small_faculty.json", "data/medium_faculty.json"])
