"""Streamlit GUI for faculty timetabling. Start with: streamlit run src/app.py

Pick a dataset and an algorithm, run it, watch the penalty go down,
see the timetable and compare all the runs you made.
"""

import os
import sys
import time

import pandas as pd
import streamlit as st

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))  # the project folder
sys.path.insert(0, ROOT)  # so "from src.xxx import" works
DATA = os.path.join(ROOT, "data")

from src.data_loader import load_instance
from src.hill_climbing import hill_climbing
from src.genetic_algorithm import genetic_algorithm
from src.memetic_algorithm import memetic_algorithm

# the algorithms you can pick
ALGORITHMS = {
    "Hill Climbing": hill_climbing,
    "Genetic Algorithm": genetic_algorithm,
    "Memetic Algorithm": memetic_algorithm,
}


def timetable_table(timetable, inst):
    """Make a table with one row per time slot and one column per room."""
    rows = []
    for day in range(inst["days"]):
        for period in range(inst["slots_per_day"]):
            row = {"Time": "Day " + str(day + 1) + " P" + str(period + 1)}
            for r in inst["rooms"]:
                row[r["id"]] = ""
            rows.append(row)
    for i in range(len(timetable)):
        slot, room = timetable[i]
        ev = inst["events"][i]
        room_id = inst["rooms"][room]["id"]
        cell = rows[slot][room_id]
        if cell != "":
            cell += " + "  # two classes in one room at the same time (a clash)
        rows[slot][room_id] = cell + ev["course"] + " " + ev["teacher"] + " (" + ", ".join(ev["groups"]) + ")"
    return pd.DataFrame(rows)


st.set_page_config(page_title="Faculty Timetabling", layout="wide")
st.title("Faculty Timetabling")

if "runs" not in st.session_state:
    st.session_state.runs = []  # every finished run, for the comparison

# ---- the parameters ----
st.sidebar.header("Parameters")
# our own datasets and the ITC-2007 benchmark files
files = sorted(f for f in os.listdir(DATA) if f.endswith(".json"))
files += sorted("itc2007/" + f for f in os.listdir(os.path.join(DATA, "itc2007")) if f.endswith(".xml"))
dataset = st.sidebar.selectbox("Dataset", files)
algorithm = st.sidebar.selectbox("Algorithm", list(ALGORITHMS))
time_limit = st.sidebar.number_input("Time limit (seconds)", min_value=1, max_value=600, value=10)
seed = st.sidebar.number_input("Seed (same seed = same run)", min_value=0, value=1)
run = st.sidebar.button("Run", type="primary")

# ---- run the algorithm ----
if run:
    try:
        inst = load_instance(os.path.join(DATA, dataset))
    except Exception as e:
        st.error("Could not load " + dataset + ": " + str(e))
        st.stop()

    bar = st.progress(0.0, text="Starting...")
    start = time.time()

    def on_progress(step, total):
        """Called by the algorithm after every step: update the progress bar."""
        done = min((time.time() - start) / time_limit, 1.0)
        bar.progress(done, text="Best penalty so far: " + str(total))

    timetable, stats = ALGORITHMS[algorithm](inst, time_limit=time_limit, on_progress=on_progress, seed=seed)
    bar.progress(1.0, text="Done")
    st.session_state.last = (algorithm, dataset, inst, timetable, stats)
    st.session_state.runs.append({
        "Run": len(st.session_state.runs) + 1,
        "Algorithm": algorithm,
        "Dataset": dataset,
        "Seed": seed,
        "Time limit (s)": time_limit,
        "Penalty": stats["penalty"],
        "Hard": stats["hard"],
        "Soft": stats["soft"],
        "Time (s)": round(stats["time"], 2),
        "History": stats["history"],
    })

# ---- the last result ----
if "last" not in st.session_state:
    st.info("Choose the parameters on the left and press Run.")
    st.stop()

algorithm, dataset, inst, timetable, stats = st.session_state.last
st.header("Result: " + algorithm + " on " + dataset)
if stats["hard"] == 0:
    st.success("No hard problems: this timetable can be used.")
else:
    st.warning("This timetable still has " + str(stats["hard"]) + " hard problems. Try a longer time limit.")

col1, col2, col3, col4 = st.columns(4)
col1.metric("Penalty", stats["penalty"])
col2.metric("Hard problems", stats["hard"])
col3.metric("Soft problems", stats["soft"])
col4.metric("Time (s)", round(stats["time"], 2))

st.subheader("Timetable")
table = timetable_table(timetable, inst)
st.dataframe(table, hide_index=True, width="stretch")
st.download_button("Download timetable (CSV)", table.to_csv(index=False),
        file_name="timetable_" + algorithm.replace(" ", "_") + "_" + os.path.basename(dataset).split(".")[0] + ".csv")

st.subheader("Best penalty while running")
st.caption("Hill climbing: one point every 1000 tries. GA and MA: one point every generation.")
st.line_chart(stats["history"])

# ---- compare all runs ----
st.header("Compare runs")
runs = pd.DataFrame(st.session_state.runs)
st.dataframe(runs.drop(columns="History"), hide_index=True, width="stretch")

# one line per run, so the runs can be compared on one chart
chart = {}
for r in st.session_state.runs:
    chart["Run " + str(r["Run"]) + " " + r["Algorithm"]] = pd.Series(r["History"])
st.line_chart(pd.DataFrame(chart))

st.download_button("Download all runs (CSV)", runs.drop(columns="History").to_csv(index=False),
        file_name="runs.csv")
if st.button("Clear runs"):
    st.session_state.clear()
    st.rerun()
