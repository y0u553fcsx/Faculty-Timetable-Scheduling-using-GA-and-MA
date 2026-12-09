import random
import time
from src.fitness import evaluate, penalty


# INITIAL POPULATION GENERATION

def random_timetable(inst, rng):
    """Generate one random timetable."""

    n_slots = inst["n_slots"]

    return [
        (rng.randrange(n_slots), rng.choice(ev["rooms_ok"]))
        for ev in inst["events"]
    ]


def generate_initial_population(inst, population_size, rng=None, seed=None):
    """Generate the initial population of random timetables."""

    if population_size <= 0:
        raise ValueError("Population size must be greater than zero.")

    if rng is None:
        rng = random.Random(seed)

    return [
        random_timetable(inst, rng)
        for _ in range(population_size)
    ]


# MUTATION

def _mutate_gene(inst, tt, i, rng):
    """Apply one mutation to an event."""

    n_slots = inst["n_slots"]

    slot, room = tt[i]
    rooms_ok = inst["events"][i]["rooms_ok"]

    op = rng.random()

    if op < 0.30 and len(rooms_ok) > 1:
        # Change the room.
        alternatives = [r for r in rooms_ok if r != room]
        tt[i] = (slot, rng.choice(alternatives))

    elif op < 0.65 and len(tt) > 1:
        # Swap time slots with another event.
        j = rng.randrange(len(tt))

        if tt[j][0] != slot:
            tt[i] = (tt[j][0], room)
            tt[j] = (slot, tt[j][1])

        elif n_slots > 1:
            tt[i] = (
                (slot + rng.randrange(1, n_slots)) % n_slots,
                room
            )

    elif n_slots > 1:
        # Change the time slot.
        tt[i] = (
            (slot + rng.randrange(1, n_slots)) % n_slots,
            room
        )


def mutate(inst, tt, rng, rate=None):
    """Return a mutated copy of a timetable."""

    n = len(tt)

    if n == 0:
        return list(tt)

    if rate is None:
        rate = 2.0 / n

    if not 0 <= rate <= 1:
        raise ValueError("Mutation rate must be between 0 and 1.")

    child = list(tt)
    changed = False

    for i in range(n):
        if rng.random() < rate:
            _mutate_gene(inst, child, i, rng)
            changed = True

    # Ensure at least one mutation when possible.
    if not changed and (
        inst["n_slots"] > 1
        or any(
            len(ev["rooms_ok"]) > 1
            for ev in inst["events"]
        )
    ):
        _mutate_gene(inst, child, rng.randrange(n), rng)

    return child


# INDIVIDUAL REPRESENTATION

class Individual:
    """Represent a timetable and its fitness."""

    __slots__ = ("tt", "hard", "soft", "penalty")

    def __init__(self, tt, hard, soft):
        self.tt = tt
        self.hard = hard
        self.soft = soft
        self.penalty = penalty(hard, soft)


# TOURNAMENT SELECTION

def tournament_selection(population, k, rng):
    """Select the best individual from a random tournament."""

    if not population:
        raise ValueError("Population cannot be empty.")

    if k <= 0:
        raise ValueError("Tournament size must be greater than zero.")

    contenders = rng.sample(
        population,
        min(k, len(population))
    )

    return min(contenders, key=lambda ind: ind.penalty)


# UNIFORM CROSSOVER

def uniform_crossover(parent1, parent2, rng):
    """Create a child by combining genes from both parents."""

    if len(parent1) != len(parent2):
        raise ValueError("Parents must have the same timetable length.")

    child = []

    for (s1, r1), (s2, r2) in zip(parent1, parent2):

        slot = s1 if rng.random() < 0.5 else s2
        room = r1 if rng.random() < 0.5 else r2

        child.append((slot, room))

    return child


# ELITISM

def select_elites(population, count):
    """Keep the best individuals unchanged."""

    if count < 0:
        raise ValueError("Elite count cannot be negative.")

    return sorted(
        population,
        key=lambda ind: ind.penalty
    )[:count]


# MAIN GENETIC ALGORITHM

def genetic_algorithm(
    inst,
    time_limit=60,
    on_progress=None,
    seed=None,
    population_size=50,
    elite_size=2,
    tournament_size=3,
    crossover_rate=0.8,
    mutation_rate=None
):
    """Run the Genetic Algorithm until penalty is 0 or the time runs out.

    Returns (best timetable, stats), the same as hill_climbing.
    """

    # Validate parameters.
    if population_size <= 0:
        raise ValueError("Population size must be greater than zero.")

    if not 0 <= elite_size <= population_size:
        raise ValueError("Invalid elite size.")

    if tournament_size <= 0:
        raise ValueError("Tournament size must be greater than zero.")

    if not 0 <= crossover_rate <= 1:
        raise ValueError("Crossover rate must be between 0 and 1.")

    if mutation_rate is not None and not 0 <= mutation_rate <= 1:
        raise ValueError("Mutation rate must be between 0 and 1.")

    # Create a random number generator.
    rng = random.Random(seed)
    start = time.time()

    # Generate the initial population.
    timetables = generate_initial_population(
        inst,
        population_size,
        rng
    )

    # Evaluate every timetable.
    population = []

    for tt in timetables:
        hard, soft = evaluate(inst, tt)
        population.append(Individual(tt, hard, soft))

    # Keep track of the best solution.
    best = min(population, key=lambda ind: ind.penalty)
    generation = 0
    clash_free_time = None
    history = [best.penalty]  # best penalty after every generation, for the plot

    # Repeat until a perfect timetable is found or the time runs out.
    while best.penalty > 0 and time.time() - start < time_limit:

        # Keep the best individuals.
        new_population = select_elites(
            population,
            elite_size
        )

        # Generate children until the population is complete.
        while len(new_population) < population_size:

            # Select two parents.
            parent1 = tournament_selection(
                population,
                tournament_size,
                rng
            )

            parent2 = tournament_selection(
                population,
                tournament_size,
                rng
            )

            # Apply crossover or copy the first parent.
            if rng.random() < crossover_rate:
                child = uniform_crossover(
                    parent1.tt,
                    parent2.tt,
                    rng
                )
            else:
                child = list(parent1.tt)

            # Mutate the child.
            child = mutate(
                inst,
                child,
                rng,
                mutation_rate
            )

            # Evaluate the child.
            hard, soft = evaluate(inst, child)

            # Add the child to the new population.
            new_population.append(
                Individual(child, hard, soft)
            )

        # Replace the old population.
        population = new_population

        # Update the best solution.
        current_best = min(
            population,
            key=lambda ind: ind.penalty
        )

        if current_best.penalty < best.penalty:
            best = current_best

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


# RUN THE ALGORITHM DIRECTLY (from the project folder: python -m src.genetic_algorithm)

if __name__ == "__main__":

    from src.data_loader import load_instance

    inst = load_instance("data/small_faculty.json")

    tt, stats = genetic_algorithm(inst, time_limit=10, seed=42)

    print("Best timetable:")
    print(tt)

    print("Hard violations:", stats["hard"])
    print("Soft violations:", stats["soft"])
    print("Total penalty:", stats["penalty"])
