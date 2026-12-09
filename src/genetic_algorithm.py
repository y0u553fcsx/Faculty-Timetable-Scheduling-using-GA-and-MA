def random_timetable(inst, rng):
    n_slots = inst["n_slots"]
    return [(rng.randrange(n_slots), rng.choice(ev["rooms_ok"])) for ev in inst["events"]]

def generate_initial_population(inst, population_size, rng=None, seed=None):
    if rng is None:
        rng = random.Random(seed)
    return [random_timetable(inst, rng) for _ in range(population_size)]

def _mutate_gene(inst, tt, i, rng):          # one random move on class i
    n_slots = inst["n_slots"]
    slot, room = tt[i]
    rooms_ok = inst["events"][i]["rooms_ok"]
    op = rng.random()
    if op < 0.30 and len(rooms_ok) > 1:                       # change room
        new = rng.choice(rooms_ok)
        while new == room:
            new = rng.choice(rooms_ok)
        tt[i] = (slot, new)
    elif op < 0.65 and len(tt) > 1:                           # swap slots of two classes
        j = rng.randrange(len(tt))
        if tt[j][0] != slot:
            tt[i] = (tt[j][0], room)
            tt[j] = (slot, tt[j][1])
        else:
            tt[i] = ((slot + rng.randrange(1, n_slots)) % n_slots, room)
    else:                                                     # change time slot
        tt[i] = ((slot + rng.randrange(1, n_slots)) % n_slots, room)

def mutate(inst, tt, rng, rate=None):
    n = len(tt)
    if rate is None:
        rate = 2.0 / n
    child = list(tt)                                          # copy: parent not modified
    changed = False
    for i in range(n):
        if rng.random() < rate:
            _mutate_gene(inst, child, i, rng)
            changed = True
    if not changed:                                           # always change at least one gene
        _mutate_gene(inst, child, rng.randrange(n), rng)
    return child

#------------------------------------------------------

