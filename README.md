# Faculty Timetable Scheduling using GA and MA

26CSCI05I Logic & Artificial Intelligence, Fall 2026 – British University in Egypt.

Builds a faculty timetable with **no clashes between classes** using a
**Genetic Algorithm (GA)** and a **Memetic Algorithm (MA)**, both written by
the team (no ready-made evolutionary libraries).

## Project structure

```
src/
  main.py               entry point (starts the GUI)
  timetable.py          problem model: classes, rooms, slots, penalty
  genetic_algorithm.py  GA
  memetic_algorithm.py  MA (GA + local search)
  hill_climbing.py      hill climbing (local search inside the MA and on its own)
  experiments.py        batch runs, statistics and plots
  gui.py                web GUI server (datasets, runs, timetable viewer, comparison)
  web/                  GUI page (HTML, JS, CSS)
tests/                  python -m unittest discover tests
data/
  small_faculty.json    small test instance
  medium_faculty.json   medium test instance
  itc2007/              ITC-2007 Track 3 benchmark files
requirements.txt
```

## Install and run

```powershell
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
python src/main.py
```

The GUI opens at http://127.0.0.1:8765 (`--port 8770`, `--no-browser`). It loads every
`data/*.json` file and saves runs in `results/workspace.sqlite3` (git-ignored).

To make an algorithm runnable in the GUI, set its `run` in `ALGORITHMS` (`src/gui.py`) to a
function `run(inst, parameters) -> (timetable, stats)` and list its `parameters`
as `{key: {label, min, max, default}}`. `stats` may include `history` and `metrics`.
Hill climbing is already connected.

## Team

| Member | Owns |
|---|---|
| Youssef Hassan | `timetable.py`, `memetic_algorithm.py`, `hill_climbing.py` |
| Zeina Alaaeldin | `genetic_algorithm.py`: main GA loop, tournament selection, uniform crossover, elitism |
| Zainab Sabit | `genetic_algorithm.py`: random initial population, mutation, GA parameter tuning; datasets in `data/`, ITC-2007 parser |
| Lian Mohammed | `experiments.py` |
| Mohammed Ashraf | `gui.py` |

## Team workflow

- Work on the files (or functions) you own, so we don't get merge conflicts. Zeina and Zainab share `genetic_algorithm.py`: each edits only her own functions and pulls often.
- Pull before you start: `git pull`
- Commit small, clear changes with your own Git account. Commit history counts as evidence of each member's contribution.
- Push when done: `git push`
