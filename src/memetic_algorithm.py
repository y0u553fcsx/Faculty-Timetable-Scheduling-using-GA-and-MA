"""Memetic Algorithm (GA + local search) for faculty timetabling."""


def local_search(timetable, instance):
    """Improve a timetable by moving clashing sessions. TODO: implement."""
    raise NotImplementedError


def memetic_algorithm(instance, population_size=50, generations=200,
                      crossover_rate=0.8, mutation_rate=0.1, on_progress=None):
    """Run the MA and return (best_timetable, stats). TODO: implement."""
    raise NotImplementedError
