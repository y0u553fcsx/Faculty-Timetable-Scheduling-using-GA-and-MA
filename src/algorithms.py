def run_ga(instance, seed):
    return genetic_algorithm(instance, seed=seed, time_limit=TIME_LIMIT)


ALGORITHMS = {
    "HC": run_hill_climbing,
    "GA": run_ga,
    "MA": run_ma,
}
