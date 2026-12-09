"""Memetic algorithm: the genetic algorithm plus a local search on the best child of every generation.

It reuses the GA's selection, crossover and mutation (genetic_algorithm.py)
and the local search from hill_climbing.py.
"""

import random
import time
from src.genetic_algorithm import (generate_initial_population, mutate, select_elites,
                                   tournament_selection, uniform_crossover)
from src.hill_climbing import local_search, score


def memetic_algorithm(inst, time_limit=60, on_progress=None, seed=None,
                      population_size=30, elite_size=2, tournament_size=3, tries=200):
    """Evolve timetables until penalty is 0 or the time runs out.

    Returns (best timetable, stats), the same as hill_climbing.
    """
    rng = random.Random(seed)  # same seed = same run
    start = time.time()
    population = [score(inst, tt) for tt in generate_initial_population(inst, population_size, rng)]
    best = min(population, key=lambda ind: ind.penalty)
    generation = 0
    clash_free_time = None
    history = [best.penalty]  # best penalty after every generation, for the plot

    while best.penalty > 0 and time.time() - start < time_limit:
        new_population = select_elites(population, elite_size)  # the best ones stay
        while len(new_population) < population_size:
            parent1 = tournament_selection(population, tournament_size, rng)
            parent2 = tournament_selection(population, tournament_size, rng)
            child = mutate(inst, uniform_crossover(parent1.tt, parent2.tt, rng), rng)
            new_population.append(score(inst, child))
        population = new_population

        # the memetic step: improve the best one with local search
        i = population.index(min(population, key=lambda ind: ind.penalty))
        population[i] = local_search(inst, population[i], rng, tries)
        best = population[i]
        generation += 1
        history.append(best.penalty)

        if best.hard == 0 and clash_free_time is None:
            clash_free_time = time.time() - start
        if on_progress is not None:
            on_progress(generation, best.penalty)

    stats = {
        "penalty": best.penalty,
        "hard": best.hard,
        "soft": best.soft,
        "generations": generation,
        "time": time.time() - start,
        "clash_free_time": clash_free_time,
        "history": history,
    }
    return best.tt, stats
