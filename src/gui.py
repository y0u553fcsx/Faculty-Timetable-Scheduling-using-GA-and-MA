"""Web GUI. Start with: python src/main.py  (opens http://127.0.0.1:8765)

Datasets and finished runs are saved in results/workspace.sqlite3.
"""
import argparse
import hashlib
import json
import math
import sqlite3
import threading
import time
import webbrowser
from contextlib import contextmanager
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

from hill_climbing import hill_climbing
from timetable import class_issues, penalty, prepare, random_timetable

SRC = Path(__file__).resolve().parent
ROOT = SRC.parent
DB = ROOT / "results" / "workspace.sqlite3"


def run_hc(inst, p):
    timetable, stats = hill_climbing(inst, p["time_limit"], seed=int(p["seed"]))
    stats["history"] = [[1000 * i, v] for i, v in enumerate(stats["history"])]
    stats["metrics"] = {"Attempts": stats["tries"]}
    return timetable, stats


# run(inst, parameters) -> (timetable, stats). run=None means not implemented yet.
ALGORITHMS = {
    "GA": dict(name="Genetic Algorithm", owner="Zeina Alaaeldin · Zainab Sabit", run=None, parameters={},
               steps=["Initialize population", "Evaluate penalties", "Select parents", "Crossover", "Mutate offspring", "Preserve elites", "Repeat generations"],
               summary="Evolve a population of candidate timetables and preserve its strongest schedules."),
    "MA": dict(name="Memetic Algorithm", owner="Youssef Hassan", run=None, parameters={},
               steps=["Initialize population", "Select parents", "Crossover", "Mutate offspring", "Improve children locally", "Evaluate and repeat"],
               summary="Combine evolutionary search with local improvements to selected offspring."),
    "HC": dict(name="Hill Climbing", owner="Youssef Hassan", run=run_hc,
               parameters=dict(time_limit=dict(label="Time limit (s)", min=1, max=600, default=10),
                               seed=dict(label="Seed", min=0, max=1_000_000, default=1)),
               steps=["Random timetable", "Score current solution", "Move slot, change room or swap slots", "Score candidate", "Accept equal or better", "Stop at zero or timeout"],
               summary="Explore one timetable at a time, accepting moves that preserve or improve its penalty."),
}
ITC_PARSER = None  # ITC-2007 .ctt text -> dataset dict (Zainab)


@contextmanager
def connect():
    c = sqlite3.connect(DB)
    try:
        with c:
            yield c
    finally:
        c.close()


def init():
    DB.parent.mkdir(exist_ok=True)
    with connect() as c:
        c.executescript("""
        CREATE TABLE IF NOT EXISTS datasets(id TEXT PRIMARY KEY,name TEXT,body TEXT,counts TEXT);
        CREATE TABLE IF NOT EXISTS runs(id INTEGER PRIMARY KEY, dataset TEXT,algorithm TEXT,body TEXT);
        CREATE TABLE IF NOT EXISTS settings(key TEXT PRIMARY KEY,value TEXT);
        """)
    for path in sorted((ROOT / "data").glob("*.json")):
        try:
            ingest(path.name, path.read_text(encoding="utf-8-sig"), False)
        except (ValueError, OSError) as e:
            print(f"Skipped {path.name}: {e}")


def check(raw):
    """Parse a dataset and make sure the timetable model can score it."""
    if len(raw) > 4_000_000:
        raise ValueError("Dataset exceeds the 4 MB limit.")
    try:
        obj = json.loads(raw)
        inst = prepare(json.loads(raw))
        penalty(random_timetable(inst), inst)
    except (KeyError, TypeError, AttributeError, IndexError, ValueError, ZeroDivisionError) as e:
        raise ValueError(f"Invalid dataset ({type(e).__name__}: {e}).")
    counts = dict(classes=len(inst["classes"]), rooms=len(inst["rooms"]), lecturers=len(inst["lecturers"]),
                  groups=len(inst["groups"]), slots=inst["num_slots"])
    return obj, counts


def ingest(name, raw, select=True):
    obj, counts = check(raw)
    data = json.dumps(obj, sort_keys=True, ensure_ascii=False)
    ident = hashlib.sha256(data.encode()).hexdigest()
    with connect() as c:
        c.execute("INSERT OR IGNORE INTO datasets VALUES(?,?,?,?)", (ident, name, data, json.dumps(counts)))
        if select or not c.execute("SELECT 1 FROM settings WHERE key='dataset'").fetchone():
            c.execute("INSERT OR REPLACE INTO settings VALUES('dataset',?)", (ident,))
    return ident


def state():
    with connect() as c:
        return dict(
            parser=dict(status="verified" if ITC_PARSER else "pending", enabled=bool(ITC_PARSER)),
            datasets=[dict(id=i, name=n, counts=json.loads(s)) for i, n, s in c.execute("SELECT id,name,counts FROM datasets ORDER BY name")],
            settings=dict(c.execute("SELECT key,value FROM settings")),
            runs=[dict(json.loads(b), id=i, dataset=d, algorithm=a) for i, d, a, b in c.execute("SELECT * FROM runs ORDER BY id DESC")],
            algorithms={k: dict({x: v for x, v in s.items() if x != "run"}, enabled=bool(s["run"]),
                                status="verified" if s["run"] else "pending") for k, s in ALGORITHMS.items()})


def dataset(ident):
    with connect() as c:
        row = c.execute("SELECT body FROM datasets WHERE id=?", (ident,)).fetchone()
    if not row:
        raise ValueError("Select an imported dataset first.")
    return json.loads(row[0])


def describe(timetable, inst):
    """Turn [slot, room] pairs into readable rows for the timetable viewer."""
    calendar = [[d, f"P{p + 1}"] for d in inst["days"] for p in range(inst["slots_per_day"])]
    issues = class_issues(timetable, inst)
    seen, rows = {}, []
    for i, (slot, room) in enumerate(timetable):
        c, r = inst["classes"][i], inst["rooms"][room]
        seen[c["id"]] = seen.get(c["id"], 0) + 1
        rows.append({"class": f'{c["id"]}-{seen[c["id"]]}', "name": c["name"], "day": calendar[slot][0],
                     "period": calendar[slot][1], "lecturer": inst["lecturer"][c["lecturer"]].get("name", c["lecturer"]),
                     "group": ", ".join(c["groups"]), "room": r["id"], "type": c["type"], "room_type": r["type"],
                     "students": sum(inst["group_size"][g] for g in c["groups"]), "capacity": r["capacity"],
                     "issues": issues[i]})
    return calendar, rows


def execute(p):
    spec = ALGORITHMS.get(p.get("algorithm"))
    if not spec or not spec["run"]:
        raise ValueError("This algorithm is not implemented yet.")
    params = p.get("parameters", {})
    if set(params) != set(spec["parameters"]):
        raise ValueError("Unsupported parameters.")
    for key, limits in spec["parameters"].items():
        val = params[key]
        if type(val) not in (float, int) or not math.isfinite(val) or not limits["min"] <= val <= limits["max"]:
            raise ValueError(f"Invalid {key}.")
    obj = dataset(p.get("dataset"))
    repeats = p.get("repeats", 1)
    if type(repeats) is not int or not 1 <= repeats <= 100:
        raise ValueError("Runs must be between 1 and 100.")
    for _ in range(repeats):
        inst = prepare(json.loads(json.dumps(obj)))
        start = time.perf_counter()
        timetable, stats = spec["run"](inst, dict(params))
        ms = 1000 * (time.perf_counter() - start)
        total, hard, soft = penalty(timetable, inst)
        calendar, rows = describe(timetable, inst)
        record = dict(calendar=calendar, rows=rows, penalty=total, hard=hard, soft=soft, ms=ms,
                      history=stats.get("history", []), metrics=stats.get("metrics", {}),
                      parameters=params, timestamp=time.time())
        with connect() as c:
            c.execute("INSERT INTO runs(dataset,algorithm,body) VALUES(?,?,?)",
                      (p["dataset"], p["algorithm"], json.dumps(record, allow_nan=False)))


class Handler(SimpleHTTPRequestHandler):
    def send_json(self, obj, status=200):
        data = json.dumps(obj).encode()
        self.send_response(status)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def do_GET(self):
        if self.path == "/api/state":
            return self.send_json(state())
        if self.path.startswith("/api/dataset/"):
            try:
                return self.send_json(dataset(self.path.rsplit("/", 1)[1]))
            except ValueError as e:
                return self.send_json({"error": str(e)}, 404)
        super().do_GET()

    def do_POST(self):
        try:
            if self.headers.get("Host") != f"127.0.0.1:{self.server.server_port}" or self.headers.get_content_type() != "application/json":
                raise ValueError("Use the local application URL.")
            size = int(self.headers.get("Content-Length", 0))
            if not 0 < size <= 8_100_000:
                raise ValueError("Invalid request size.")
            p = json.loads(self.rfile.read(size))
            if self.path == "/api/import":
                ingest(str(p["name"])[:180], p["raw"])
            elif self.path == "/api/benchmark":
                if not ITC_PARSER:
                    raise ValueError("The ITC-2007 parser is not implemented yet.")
                ingest(str(p["name"])[:180], json.dumps(ITC_PARSER(p["raw"])))
            elif self.path == "/api/select":
                dataset(p["dataset"])
                with connect() as c:
                    c.execute("INSERT OR REPLACE INTO settings VALUES('dataset',?)", (p["dataset"],))
            elif self.path == "/api/run":
                execute(p)
            else:
                return self.send_json({"error": "Unknown operation"}, 404)
            self.send_json(state())
        except Exception as e:
            self.send_json({"error": str(e)}, 400)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--port", type=int, default=8765)
    parser.add_argument("--no-browser", action="store_true")
    args = parser.parse_args()
    init()
    with ThreadingHTTPServer(("127.0.0.1", args.port), partial(Handler, directory=str(SRC / "web"))) as server:
        url = f"http://127.0.0.1:{server.server_port}"
        print(url, flush=True)
        if not args.no_browser:
            threading.Timer(.3, webbrowser.open, args=(url,)).start()
        server.serve_forever()
