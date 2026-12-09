# Faculty Timetable Scheduling using GA and MA

26CSCI05I Logic & Artificial Intelligence, Fall 2026 – British University in Egypt.

Builds a faculty timetable with **no clashes between classes** using a
**Genetic Algorithm (GA)** and a **Memetic Algorithm (MA)**, both written by
the team (no ready-made evolutionary libraries).

## Project structure

```
src/
  timetable.py          problem model: classes, rooms, slots, penalty
  genetic_algorithm.py  GA
  memetic_algorithm.py  MA (GA + local search)
  hill_climbing.py      hill climbing (local search inside the MA and on its own)
  experiments.py        batch runs, statistics and plots
  app.py                Streamlit GUI (run, view timetable, compare runs)
data/
  small_faculty.json    small test instance
  medium_faculty.json   medium test instance
  itc2007/              ITC-2007 Track 3 benchmark files
requirements.txt
```

## Install and run

Open PowerShell **in the project folder** (the folder with this README), then run:

```powershell
python -m pip install -r requirements.txt
python -m streamlit run src/app.py
```

When the terminal says `You can now view your Streamlit app`, open http://localhost:8501
in your browser. Keep the terminal open while you use the app (Ctrl+C stops it).
The first time, Streamlit asks for an email in the terminal: just press Enter.

Pick a dataset (`data/*.json`), an algorithm, a time limit
and a seed, then press Run. Every run is added to the comparison table, and the timetable
and the runs can be downloaded as CSV.

To add an algorithm to the GUI, remove the `#` in front of it in `ALGORITHMS` (`src/app.py`).
It must work like `hill_climbing(inst, time_limit, on_progress, seed) -> (timetable, stats)`.

To run the experiments (takes a few minutes, results are saved in `results/`):

```powershell
python src/experiments.py
```

## Team

| Member | Owns |
|---|---|
| Youssef Hassan | `timetable.py`, `memetic_algorithm.py`, `hill_climbing.py` |
| Zeina Alaaeldin | `genetic_algorithm.py`: main GA loop, tournament selection, uniform crossover, elitism |
| Zainab Sabit | `genetic_algorithm.py`: random initial population, mutation, GA parameter tuning; datasets in `data/`, ITC-2007 parser |
| Lian Mohammed | `experiments.py` |
| Mohammed Ashraf | `app.py` |

## Team workflow

- Work on the files (or functions) you own, so we don't get merge conflicts. Zeina and Zainab share `genetic_algorithm.py`: each edits only her own functions and pulls often.
- Pull before you start: `git pull`
- Commit small, clear changes with your own Git account. Commit history counts as evidence of each member's contribution.
- Push when done: `git push`
