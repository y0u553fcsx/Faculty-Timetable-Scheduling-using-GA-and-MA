# Data

Slots are numbered 0 .. days * slots_per_day - 1. Slot `s` is day `s // slots_per_day`
(0-4, Sun-Thu) and period `s % slots_per_day`.

| File | Classes | Rooms | Teachers | Groups | Weekly slots |
|---|---|---|---|---|---|
| `small_faculty.json` | 34 | 6 | 8 | 4 | 30 (5 days x 6) |
| `medium_faculty.json` | 95 | 10 | 20 | 8 | 40 (5 days x 8) |
| `large_faculty.json` | 226 | 14 | 40 | 16 | 40 (5 days x 8) |
| `itc2007/` | ITC-2007 Track 3 instances comp01, comp02, comp07 (.xml and .ctt) | | | | |

Fields of the faculty JSON files:
- `name`, `days`, `slots_per_day`: size of the weekly grid
- `rooms`: `id`, `capacity`
- `courses`: `id`, `teacher`, `groups` (list), `students`, `sessions` (classes per week)
- `teacher_unavailable`: teacher id -> list of slots the teacher cannot teach (hard)
- `teacher_preferred`: teacher id -> list of preferred slots (soft)
- `capacity_soft`: false for our datasets (room capacity is a hard rule)

Each session of a course is one class to place in a (slot, room).
