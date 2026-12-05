"""Genetic Algorithm for faculty timetabling."""


def genetic_algorithm(instance, population_size=50, generations=200,
                      crossover_rate=0.8, mutation_rate=0.1, on_progress=None):
    """Run the GA and return (best_timetable, stats).

    on_progress(generation, best_fitness) is called each generation so the GUI
    can show progress.

    TODO: implement initial population, selection, crossover, mutation.
    """
    raise NotImplementedError
