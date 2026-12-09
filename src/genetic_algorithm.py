
import random
from src.fitness import penalty


# INITIAL POPULATION GENERATION

def random_timetable(inst, rng):
    # Get the total number of available time slots.
    n_slots = inst["n_slots"]

    # Create a random timetable.
    # Each event receives:
    # 1. A random time slot.
    # 2. A random room from its allowed rooms.
    return [
        (rng.randrange(n_slots), rng.choice(ev["rooms_ok"]))
        for ev in inst["events"]
    ]


def generate_initial_population(inst, population_size, rng=None, seed=None):
    # Create a random number generator if one was not provided.
    # Using a seed makes the results reproducible.
    if rng is None:
        rng = random.Random(seed)

    # Generate the requested number of random timetables.
    return [
        random_timetable(inst, rng)
        for _ in range(population_size)
    ]


# MUTATION

def _mutate_gene(inst, tt, i, rng):
    # Perform one random mutation on the event at index i.
    n_slots = inst["n_slots"]

    # Get the current time slot and room of this event.
    slot, room = tt[i]

    # Get the rooms allowed for this event.
    rooms_ok = inst["events"][i]["rooms_ok"]

    # Randomly decide which mutation operation to perform.
    op = rng.random()

    if op < 0.30 and len(rooms_ok) > 1:
        # Change the event's room to a different allowed room.
        new = rng.choice(rooms_ok)

        while new == room:
            new = rng.choice(rooms_ok)

        tt[i] = (slot, new)

    elif op < 0.65 and len(tt) > 1:
        # Swap the time slots of two randomly selected events.
        j = rng.randrange(len(tt))

        if tt[j][0] != slot:
            tt[i] = (tt[j][0], room)
            tt[j] = (slot, tt[j][1])

        else:
            # If both events have the same slot,
            # assign a different random slot to the current event.
            tt[i] = (
                (slot + rng.randrange(1, n_slots)) % n_slots,
                room
            )

    else:
        # Change the current event's time slot.
        tt[i] = (
            (slot + rng.randrange(1, n_slots)) % n_slots,
            room
        )


def mutate(inst, tt, rng, rate=None):
    # Determine the number of events in the timetable.
    n = len(tt)

    # Set the default mutation rate if no rate was provided.
    if rate is None:
        rate = 2.0 / n

    # Create a copy so the original parent timetable is not modified.
    child = list(tt)

    # Track whether at least one gene has been changed.
    changed = False

    # Check each event to determine whether it should be mutated.
    for i in range(n):
        if rng.random() < rate:
            _mutate_gene(inst, child, i, rng)
            changed = True

    # Ensure that at least one gene is mutated.
    if not changed:
        _mutate_gene(inst, child, rng.randrange(n), rng)

    return child


# INDIVIDUAL REPRESENTATION

class Individual:

    # Restrict the attributes that can be stored in an Individual.
    __slots__ = ("tt", "hard", "soft", "penalty")

    def __init__(self, tt, hard, soft):
        # Store the timetable and its constraint penalties.
        self.tt = tt
        self.hard = hard
        self.soft = soft

        # Calculate the total penalty using the shared penalty function.
        self.penalty = penalty(hard, soft)


# TOURNAMENT SELECTION

def tournament_selection(population, k, rng):
    # Randomly select k individuals from the population.
    # If k is larger than the population, select all available individuals.
    contenders = rng.sample(
        population,
        min(k, len(population))
    )

    # Return the individual with the lowest penalty.
    return min(
        contenders,
        key=lambda ind: ind.penalty
    )


# UNIFORM CROSSOVER

def uniform_crossover(parent1, parent2, rng):
    # Create an empty list for the child timetable.
    child = []

    # Process corresponding events from both parents.
    for (s1, r1), (s2, r2) in zip(parent1, parent2):

        # Randomly inherit the time slot from either parent.
        slot = s1 if rng.random() < 0.5 else s2

        # Randomly inherit the room from either parent.
        room = r1 if rng.random() < 0.5 else r2

        # Add the inherited time slot and room to the child.
        child.append((slot, room))

    # Return the newly created child timetable.
    return child


# ELITISM

def select_elites(population, count):
    # Sort individuals by penalty in ascending order.
    # Lower penalties represent better timetables.
    # Return the best 'count' individuals unchanged.
    return sorted(
        population,
        key=lambda ind: ind.penalty
    )[:count]

# MAIN GENETIC ALGORITHM

def genetic_algorithm(
    inst,
    population_size=50,
    generations=100,
    elite_size=2,
    tournament_size=3,
    crossover_rate=0.8,
    mutation_rate=None,
    seed=None
):
    # Create a random number generator.
    rng = random.Random(seed)

    # Generate the initial population.
    timetables = generate_initial_population(
        inst, population_size, rng
    )

    # Evaluate every timetable and create Individual objects.
    population = []

    for tt in timetables:
        hard, soft = evaluate(inst, tt)
        population.append(Individual(tt, hard, soft))

    # Keep track of the best solution.
    best = min(population, key=lambda ind: ind.penalty)

    # Repeat the algorithm for the given number of generations.
    for generation in range(generations):

        # Stop if a perfect timetable is found.
        if best.penalty == 0:
            break

        # Keep the best individuals for the next generation.
        new_population = select_elites(population, elite_size)

        # Create children until the new population is complete.
        while len(new_population) < population_size:

            # Select two parents.
            parent1 = tournament_selection(
                population, tournament_size, rng
            )

            parent2 = tournament_selection(
                population, tournament_size, rng
            )

            # Apply crossover or copy the first parent.
            if rng.random() < crossover_rate:
                child = uniform_crossover(
                    parent1.tt, parent2.tt, rng
                )
            else:
                child = list(parent1.tt)

            # Mutate the child timetable.
            child = mutate(
                inst, child, rng, mutation_rate
            )

            # Evaluate the child.
            hard, soft = evaluate(inst, child)

            # Add the child to the new population.
            new_population.append(
                Individual(child, hard, soft)
            )

        # Replace the old population with the new one.
        population = new_population

        # Update the best solution.
        current_best = min(
            population,
            key=lambda ind: ind.penalty
        )

        if current_best.penalty < best.penalty:
            best = current_best

        # Display progress.
        print(
            f"Generation {generation + 1}: "
            f"Hard = {best.hard}, "
            f"Soft = {best.soft}, "
            f"Penalty = {best.penalty}"
        )

    return best# MAIN GENETIC ALGORITHM

def genetic_algorithm(
    inst,
    population_size=50,
    generations=100,
    elite_size=2,
    tournament_size=3,
    crossover_rate=0.8,
    mutation_rate=None,
    seed=None
):
    # Create a random number generator.
    rng = random.Random(seed)

    # Generate the initial population.
    timetables = generate_initial_population(
        inst, population_size, rng
    )

    # Evaluate every timetable and create Individual objects.
    population = []

    for tt in timetables:
        hard, soft = evaluate(inst, tt)
        population.append(Individual(tt, hard, soft))

    # Keep track of the best solution.
    best = min(population, key=lambda ind: ind.penalty)

    # Repeat the algorithm for the given number of generations.
    for generation in range(generations):

        # Stop if a perfect timetable is found.
        if best.penalty == 0:
            break

        # Keep the best individuals for the next generation.
        new_population = select_elites(population, elite_size)

        # Create children until the new population is complete.
        while len(new_population) < population_size:

            # Select two parents.
            parent1 = tournament_selection(
                population, tournament_size, rng
            )

            parent2 = tournament_selection(
                population, tournament_size, rng
            )

            # Apply crossover or copy the first parent.
            if rng.random() < crossover_rate:
                child = uniform_crossover(
                    parent1.tt, parent2.tt, rng
                )
            else:
                child = list(parent1.tt)

            # Mutate the child timetable.
            child = mutate(
                inst, child, rng, mutation_rate
            )

            # Evaluate the child.
            hard, soft = evaluate(inst, child)

            # Add the child to the new population.
            new_population.append(
                Individual(child, hard, soft)
            )

        # Replace the old population with the new one.
        population = new_population

        # Update the best solution.
        current_best = min(
            population,
            key=lambda ind: ind.penalty
        )

        if current_best.penalty < best.penalty:
            best = current_best

        # Display progress.
        print(
            f"Generation {generation + 1}: "
            f"Hard = {best.hard}, "
            f"Soft = {best.soft}, "
            f"Penalty = {best.penalty}"
        )

    return best

if __name__ == "__main__":

    from src.data_loader import load_instance

    inst = load_instance("data/small_faculty.json")

    best = genetic_algorithm(
        inst,
        population_size=50,
        generations=100,
        seed=42
    )

    print("\nBest timetable:")
    print(best.tt)

    print("Hard violations:", best.hard)
    print("Soft violations:", best.soft)
    print("Total penalty:", best.penalty)