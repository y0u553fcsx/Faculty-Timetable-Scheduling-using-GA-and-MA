"""Streamlit GUI for faculty timetabling. Start with: streamlit run src/app.py

Pick a dataset and an algorithm, run it, watch the penalty go down,
see the timetable and compare all the runs you made.
"""

import os
import time

import pandas as pd
import streamlit as st

from timetable import load_instance
from hill_climbing import hill_climbing
# from genetic_algorithm import genetic_algorithm
# from memetic_algorithm import memetic_algorithm

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))  # the project folder
DATA = os.path.join(ROOT, "data")

# the algorithms you can pick (remove the # when GA and MA are ready)
ALGORITHMS = {
    "Hill Climbing": hill_climbing,
    # "Genetic Algorithm": genetic_algorithm,
    # "Memetic Algorithm": memetic_algorithm,
}


def timetable_table(timetable, inst):
    """Make a table with one row per time slot and one column per room."""
    rows = []
    for day in inst["days"]:
        for period in range(inst["slots_per_day"]):
            row = {"Time": day + " P" + str(period + 1)}
            for r in inst["rooms"]:
                row[r["id"]] = ""
            rows.append(row)
    for i in range(len(timetable)):
        slot, room = timetable[i]
        c = inst["classes"][i]
        cell = rows[slot][inst["rooms"][room]["id"]]
        if cell != "":
            cell += " + "  # two classes in one room at the same time (a clash)
        rows[slot][inst["rooms"][room]["id"]] = cell + c["id"] + " " + c["lecturer"] + " (" + ", ".join(c["groups"]) + ")"
    return pd.DataFrame(rows)


st.set_page_config(page_title="Faculty Timetabling", layout="wide")
st.title("Faculty Timetabling")

if "runs" not in st.session_state:
    st.session_state.runs = []  # every finished run, for the comparison

# ---- the parameters ----
st.sidebar.header("Parameters")
files = sorted(f for f in os.listdir(DATA) if f.endswith(".json"))
dataset = st.sidebar.selectbox("Dataset", files)
algorithm = st.sidebar.selectbox("Algorithm", list(ALGORITHMS))
st.sidebar.caption("Genetic and Memetic Algorithm will be added when they are ready.")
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

    def on_progress(tries, total):
        """Called by the algorithm every 1000 tries: update the progress bar."""
        done = min((time.time() - start) / time_limit, 1.0)
        bar.progress(done, text=str(tries) + " tries, penalty " + str(total))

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
                   file_name="timetable_" + algorithm.replace(" ", "_") + "_" + dataset.replace(".json", "") + ".csv")

st.subheader("Penalty while running (one point every 1000 tries)")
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
