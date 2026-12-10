# Faculty Timetable Scheduling using GA and MA

26CSCI05I Logic & Artificial Intelligence, Fall 2026 – British University in Egypt.

Builds a faculty timetable with **no clashes between classes** using a
**Genetic Algorithm (GA)** and a **Memetic Algorithm (MA)**, both written by
the team (no ready-made evolutionary libraries).

## Project structure

```
src/
  data_loader.py        loads a dataset (our JSON files or ITC-2007) into one format
  fitness.py            counts hard and soft problems, penalty = 100 * hard + soft
  genetic_algorithm.py  GA
  memetic_algorithm.py  MA (GA + local search on the best child of every generation)
  hill_climbing.py      hill climbing (local search inside the MA and on its own)
  experiments.py        batch runs, statistics and plots
  app.py                Streamlit GUI (run, view timetable, compare runs)
  main.py               entry point: starts the GUI
data/
  small_faculty.json    small test instance
  medium_faculty.json   medium test instance
  large_faculty.json    large test instance
  itc2007/              ITC-2007 Track 3 benchmark files
tests/                  python -m pytest tests
run_itc.py              runs the GA on the ITC-2007 files
requirements.txt
```

## Install and run

Open PowerShell **in the project folder** (the folder with this README), then run:

```powershell
python -m pip install -r requirements.txt
python src/main.py
```

(`python -m streamlit run src/app.py` does the same.)

When the terminal says `You can now view your Streamlit app`, open http://localhost:8501
in your browser. Keep the terminal open while you use the app (Ctrl+C stops it).
The first time, Streamlit asks for an email in the terminal: just press Enter.

Pick a dataset (`data/*.json` or `data/itc2007/*.xml`), an algorithm, a time limit
and a seed, then press Run. Every run is added to the comparison table, and the timetable
and the runs can be downloaded as CSV.

All three algorithms work the same way: `algorithm(inst, time_limit, on_progress, seed)`
returns `(timetable, stats)`, so the GUI and the experiments can run any of them.

To run the experiments (takes a few minutes, results are saved in `results/`):

```powershell
python src/experiments.py
```

To run the GA on the ITC-2007 files, or the tests (`pip install pytest` first):

```powershell
python run_itc.py
python -m pytest tests
```

## Team

| Member | Owns |
|---|---|
| Youssef Hassan | `memetic_algorithm.py`, `hill_climbing.py` |
| Zeina Alaaeldin | `genetic_algorithm.py`: main GA loop, tournament selection, uniform crossover, elitism |
| Zainab Sabit | `genetic_algorithm.py`: random initial population, mutation, GA parameter tuning; datasets in `data/`, `data_loader.py`, `fitness.py`, ITC-2007 parser |
| Lian Mohammed | `experiments.py` |
| Mohammed Ashraf | `app.py` |

## Team workflow

- Work on the files (or functions) you own, so we don't get merge conflicts. Zeina and Zainab share `genetic_algorithm.py`: each edits only her own functions and pulls often.
- Pull before you start: `git pull`
- Commit small, clear changes with your own Git account. Commit history counts as evidence of each member's contribution.
- Push when done: `git push`
