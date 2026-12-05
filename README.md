# Faculty Timetabling – AI Phase 2 (Project 12)

26CSCI05I Logic & Artificial Intelligence, Fall 2026 – British University in Egypt.

Builds a faculty timetable with **no clashes between classes** using a
**Genetic Algorithm (GA)** and a **Memetic Algorithm (MA)**, both written by
the team (no ready-made evolutionary libraries).

## Project structure

```
src/
  main.py               entry point (starts the GUI)
  timetable.py          problem model: courses, rooms, slots, clash/fitness checks
  genetic_algorithm.py  GA
  memetic_algorithm.py  MA (GA + local search)
  gui.py                Tkinter GUI
data/
  sample_instance.json  small test instance
requirements.txt
```

## Install and run

```powershell
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
python src/main.py
```

## Deadline

Final submission: **Wednesday 9 December 2026, 11:59 PM**.
Submit `G[Group]_P12_Implementation.zip` and `G[Group]_P12_Phase2_Report.pdf`.
The ZIP also needs `UserManual.pdf`.

## Team workflow

- Pull before you start: `git pull`
- Commit small, clear changes with your own Git account. Commit history counts as evidence of each member's contribution.
- Push when done: `git push`
